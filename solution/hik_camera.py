# -*- coding: utf-8 -*-
"""
海康威视（Hikrobot）工业相机采集封装（MVS 5.x Python SDK）
================================================================
已在实机验证：MV-CE013-50GC，1280×960，GigE。
MVS V5.1.2（2026-11-27）安装后：
  · Python 封装：C:\\Program Files (x86)\\MVS\\Development\\Samples\\Python\\MvImport
  · 运行时 DLL：C:\\Program Files (x86)\\Common Files\\MVS\\Runtime\\Win64_x64
本模块会自动寻找上述路径，并注册 DLL 搜索目录。
API（MVS 5.x）：MV_CC_Initialize → EnumDevices → CreateHandle(设备信息结构体)
→ OpenDevice(MV_ACCESS_Exclusive, 0) → SetEnumValue(TriggerMode/PixelFormat)
→ StartGrabbing → GetImageBuffer / FreeImageBuffer → StopGrabbing → CloseDevice。

典型调用：
    cam = HikCamera(); cam.open(); frame = cam.read(); cam.close()
    frame 为 OpenCV BGR, H×W×3（相机输出 RGB8，已在 read() 中转成 BGR）。
"""
import ctypes
import glob
import importlib
import os
import sys
import time

import cv2
import numpy as np

_LOADED = False
_DLL_DIRS = []


def _ptr_bits():
    return 64 if sys.maxsize > 2 ** 32 else 32


def _candidate_mvs_dirs():
    cands = []
    env = os.environ.get("MVS_PYTHON_PATH")
    if env:
        cands.append(env)
    roots = [r"C:\Program Files (x86)\MVS", r"C:\Program Files\MVS",
             r"C:\Program Files (x86)\Hikrobot", r"C:\Program Files\Hikrobot"]
    for root in roots:
        for pat in (r"Development\Samples\Python\MvImport", r"Samples\Python\MvImport"):
            cands.append(os.path.join(root, pat))
        if os.path.isdir(root):
            for h in glob.glob(os.path.join(root, "**", "MvCameraControl_class.py"), recursive=True)[:3]:
                cands.append(os.path.dirname(h))
    return cands


def _candidate_runtime_dirs():
    bits = _ptr_bits()
    dirs = []
    env = os.environ.get("MVCAM_COMMON_RUNENV")
    # 注意：机器变量 MVCAM_COMMON_RUNENV 指向 Development，不是运行时 DLL 所在目录
    for base in (r"C:\Program Files (x86)\Common Files\MVS\Runtime", r"C:\Program Files\Common Files\MVS\Runtime"):
        for sub in (("Win64_x64",) if bits == 64 else ("Win32_i86",)):
            dirs.append(os.path.join(base, sub))
    # 也参考 MVS 安装目录
    dirs += [r"C:\Program Files (x86)\MVS\Runtime\Win64_x64", r"C:\Program Files\MVS\Runtime\Win64_x64"]
    return [d for d in dirs if os.path.isdir(d)]


def load_mvs_api():
    global _LOADED, _DLL_DIRS
    if _LOADED:
        return True
    tried = []
    for d in _candidate_runtime_dirs():
        if d not in _DLL_DIRS:
            _DLL_DIRS.append(d)
            try:
                os.add_dll_directory(d)
            except Exception:
                pass
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
    for c in _candidate_mvs_dirs():
        tried.append(c)
        if os.path.isdir(c) and c not in sys.path:
            sys.path.insert(0, c)
    try:
        for modname in ("MvCameraControl_class", "CameraParams_header",
                        "CameraParams_const", "MvErrorDefine_const", "PixelType_header"):
            try:
                mod = importlib.import_module(modname)
                globals().update({k: v for k, v in vars(mod).items() if not k.startswith("_")})
            except Exception:
                continue
        if "MvCamera" not in globals():
            raise ImportError("MvCamera class not found")
        _LOADED = True
        return True
    except Exception as e:
        raise ImportError(
            "无法导入海康 MVS Python SDK（%s）。\n"
            "请确认实验室电脑已安装 MVS 客户端，其 MvImport 目录存在，"
            "必要时设置环境变量 MVS_PYTHON_PATH 指向该目录。\n已尝试：\n  " % e + "\n  ".join(tried[:8]))


class HikCamera:
    """海康 GigE/USB 工业相机：枚举→打开→设置→取流。"""

    def __init__(self, exposure_us=16000.0, gain=0.0, auto_brightness=True):
        self.exposure_us = float(exposure_us)
        self.gain = float(gain)
        self.auto_brightness = auto_brightness
        self.last_mean = None
        self.cam = None
        self.is_open = False
        self.out_frame = None
        self.pixel_type = None
        self.model = ""
        self.serial = ""
        self.ip = ""
        self.width = 0
        self.height = 0
        self._warned_pixel = False
        self._sdk_inited = False

    def _enum(self):
        MV_GIGE_DEVICE = globals().get("MV_GIGE_DEVICE", 1)
        MV_USB_DEVICE = globals().get("MV_USB_DEVICE", 4)
        tlayer = MV_GIGE_DEVICE | MV_USB_DEVICE
        for name in ("MV_GENTL_CAMERALINK_DEVICE", "MV_GENTL_CXP_DEVICE", "MV_GENTL_XOF_DEVICE", "MV_GENTL_XOC_DEVICE"):
            if name in globals():
                tlayer |= globals()[name]
        devList = globals()["MV_CC_DEVICE_INFO_LIST"]()
        ret = MvCamera.MV_CC_EnumDevices(tlayer, devList)
        if ret != 0:
            raise RuntimeError("MV_CC_EnumDevices failed, ret=0x%08X" % (ret & 0xFFFFFFFF))
        return devList

    def open(self):
        load_mvs_api()
        try:
            MvCamera.MV_CC_Initialize()
            self._sdk_inited = True
        except Exception:
            pass
        devList = self._enum()
        if devList.nDeviceNum == 0:
            raise RuntimeError("未发现海康工业相机：请检查网线、相机电源以及本机网口 IP 是否与相机同网段")
        info = ctypes.cast(devList.pDeviceInfo[0], ctypes.POINTER(globals()["MV_CC_DEVICE_INFO"])).contents
        # 读取型号 / 序列号 / IP（若结构体可用）
        try:
            tl = int(info.nTLayerType)
            if tl in (globals().get("MV_GIGE_DEVICE", 1), globals().get("MV_GENTL_GIGE_DEVICE", 0x10A)):
                gi = info.SpecialInfo.stGigEInfo
                self.model = bytes(gi.chModelName).split(b"\x00")[0].decode("utf-8", "ignore")
                self.serial = bytes(gi.chSerialNumber).split(b"\x00")[0].decode("utf-8", "ignore")
                ip = int(gi.nCurrentIp)
                self.ip = "%d.%d.%d.%d" % ((ip >> 24) & 255, (ip >> 16) & 255, (ip >> 8) & 255, ip & 255)
            else:
                ui = info.SpecialInfo.stUsb3VInfo
                self.model = bytes(ui.chModelName).split(b"\x00")[0].decode("utf-8", "ignore")
                self.serial = bytes(ui.chSerialNumber).split(b"\x00")[0].decode("utf-8", "ignore")
        except Exception:
            pass

        self.cam = MvCamera()
        # MVS 5.x：CreateHandle 接收 MV_CC_DEVICE_INFO 结构体内容；旧版则接收指针
        ret = self.cam.MV_CC_CreateHandle(info)
        if ret != 0:
            try:
                ret = self.cam.MV_CC_CreateHandle(devList.pDeviceInfo[0])
            except Exception:
                pass
        if ret != 0:
            raise RuntimeError("MV_CC_CreateHandle failed, ret=0x%08X" % (ret & 0xFFFFFFFF))

        MV_EXCL = globals().get("MV_ACCESS_Exclusive", 1)
        ret = self.cam.MV_CC_OpenDevice(MV_EXCL, 0)
        if ret != 0:
            try:
                ret = self.cam.MV_CC_OpenDevice(globals().get("MV_ACCESS_Control", 3), 1)
            except Exception:
                pass
        if ret != 0:
            raise RuntimeError("MV_CC_OpenDevice failed, ret=0x%08X（相机可能被 MVS 客户端等占用，请关闭 MVS 预览后重试）" % (ret & 0xFFFFFFFF))

        # 最佳包长（GigE）
        try:
            nps = self.cam.MV_CC_GetOptimalPacketSize()
            if int(nps) > 0:
                self.cam.MV_CC_SetIntValue("GevSCPSPacketSize", int(nps))
        except Exception:
            pass
        # 连续自由采集
        try:
            self.cam.MV_CC_SetEnumValue("TriggerMode", globals().get("MV_TRIGGER_MODE_OFF", 0))
        except Exception:
            pass
        # 像素格式：优先 RGB8（实测 MV-CE013-50GC 支持），其次 BGR8
        self.pixel_type = None
        for name in ("PixelType_Gvsp_RGB8_Packed", "PixelType_Gvsp_BGR8_Packed"):
            if name in globals():
                try:
                    if self.cam.MV_CC_SetEnumValue("PixelFormat", globals()[name]) == 0:
                        self.pixel_type = globals()[name]
                        break
                except Exception:
                    pass
        # 手动曝光 + 手动增益（本机实测：笔记本屏幕补光下 16000 us、Gain=0 dB 画面均值约 134）
        # 关闭相机的自动曝光（其默认目标偏暗，实测仅约 4.3 ms 画面很暗），改为按画面均值自适应调曝光。
        for node in ("ExposureAuto", "GainAuto"):
            try:
                self.cam.MV_CC_SetEnumValue(node, 0)
            except Exception:
                pass
        try:
            self.cam.MV_CC_SetFloatValue("Gain", self.gain)
            self.cam.MV_CC_SetFloatValue("ExposureTime", self.exposure_us)
        except Exception:
            pass

        try:
            self.out_frame = globals()["MV_FRAME_OUT"]()
            ctypes.memset(ctypes.byref(self.out_frame), 0, ctypes.sizeof(self.out_frame))
        except Exception as e:
            raise RuntimeError("MVS Python SDK 缺少 MV_FRAME_OUT 定义：%s" % e)

        ret = self.cam.MV_CC_StartGrabbing()
        if ret != 0:
            raise RuntimeError("MV_CC_StartGrabbing failed, ret=0x%08X" % (ret & 0xFFFFFFFF))
        self.is_open = True
        if self.auto_brightness:
            self._adapt_brightness()
        return True

    def _adapt_brightness(self, target=130.0):
        """读几帧，按画面均值自动调曝光，使打印图/现场图不过暗不过曝。"""
        cur = self.exposure_us
        for _ in range(7):
            f = self.read(1200)
            if f is None:
                time.sleep(0.05)
                continue
            mean = float(f.mean())
            self.last_mean = mean
            if 70.0 <= mean <= 190.0:
                return mean
            factor = target / max(mean, 1.0)
            factor = min(max(factor, 0.3), 3.0)
            cur = min(max(cur * factor, 80.0), 150000.0)
            try:
                self.cam.MV_CC_SetFloatValue("ExposureTime", float(cur))
                self.exposure_us = cur
            except Exception:
                pass
            time.sleep(0.15)
        return self.last_mean

    def read(self, timeout_ms=1000):
        """取一帧 BGR 图像（H×W×3 uint8）；失败返回 None。"""
        if not self.is_open or self.cam is None:
            return None
        try:
            out = globals()["MV_FRAME_OUT"]()
            ctypes.memset(ctypes.byref(out), 0, ctypes.sizeof(out))
            ret = self.cam.MV_CC_GetImageBuffer(out, int(timeout_ms))
            if ret != 0 or out.pBufAddr is None:
                return None
            fi = out.stFrameInfo
            w, h, n = int(fi.nWidth), int(fi.nHeight), int(fi.nFrameLen)
            if w <= 0 or h <= 0 or n <= 0:
                self.cam.MV_CC_FreeImageBuffer(out)
                return None
            # 复制缓冲区内容（Free 之前）
            arr = np.ctypeslib.as_array(out.pBufAddr, shape=(n,)).copy()
            self.cam.MV_CC_FreeImageBuffer(out)
            self.width, self.height = w, h
            rgb_type = globals().get("PixelType_Gvsp_RGB8_Packed", 0x02180014)
            bgr_type = globals().get("PixelType_Gvsp_BGR8_Packed", 0x02180015)
            pt = int(fi.enPixelType)
            if pt == rgb_type:
                frame = arr.reshape(h, w, 3)[:, :, ::-1].copy()
            elif pt == bgr_type:
                frame = arr.reshape(h, w, 3).copy()
            else:
                if not self._warned_pixel:
                    print("HikCamera.read: 未预期的 PixelType=0x%X，按 RGB8 解释" % pt)
                    self._warned_pixel = True
                frame = arr.reshape(h, w, 3)[:, :, ::-1].copy()
            return frame
        except Exception as e:
            if not self._warned_pixel:
                print("HikCamera.read error:", e)
                self._warned_pixel = True
            return None

    def close(self):
        if self.cam is not None:
            try:
                self.cam.MV_CC_StopGrabbing()
            except Exception:
                pass
            try:
                self.cam.MV_CC_CloseDevice()
            except Exception:
                pass
            try:
                self.cam.MV_CC_DestroyHandle()
            except Exception:
                pass
        if self._sdk_inited:
            try:
                MvCamera.MV_CC_Finalize()
            except Exception:
                pass
            self._sdk_inited = False
        self.is_open = False
        self.cam = None


class UsbCamera:
    """普通 USB 摄像头 / 笔记本相机（OpenCV 后端），用于排练或后备。"""

    def __init__(self, index=0):
        self.index = index
        self.cap = None
        self.is_open = False

    def open(self):
        self.cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(self.index)
        if not self.cap.isOpened():
            raise RuntimeError("无法打开 USB/笔记本摄像头 index=%d" % self.index)
        try:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        except Exception:
            pass
        self.is_open = True
        if self.auto_brightness:
            self._adapt_brightness()
        return True

    def _adapt_brightness(self, target=130.0):
        """读几帧，按画面均值自动调曝光，使打印图/现场图不过暗不过曝。"""
        cur = self.exposure_us
        for _ in range(7):
            f = self.read(1200)
            if f is None:
                time.sleep(0.05)
                continue
            mean = float(f.mean())
            self.last_mean = mean
            if 70.0 <= mean <= 190.0:
                return mean
            factor = target / max(mean, 1.0)
            factor = min(max(factor, 0.3), 3.0)
            cur = min(max(cur * factor, 80.0), 150000.0)
            try:
                self.cam.MV_CC_SetFloatValue("ExposureTime", float(cur))
                self.exposure_us = cur
            except Exception:
                pass
            time.sleep(0.15)
        return self.last_mean

    def read(self, timeout_ms=1000):
        if not self.is_open:
            return None
        ok, frame = self.cap.read()
        return frame if ok else None

    def close(self):
        if self.cap is not None:
            self.cap.release()
        self.is_open = False


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="实时预览窗口（按 q 或 ESC 退出）")
    ap.add_argument("--out", default="camera_snapshot.jpg")
    ap.add_argument("--frames", type=int, default=5)
    a = ap.parse_args()
    cam = HikCamera()
    cam.open()
    print("opened:", cam.model, cam.serial, cam.ip, "pixel_type=0x%X" % (cam.pixel_type or 0))
    if a.live:
        while True:
            f = cam.read(1000)
            if f is None:
                continue
            cv2.imshow("Hikvision live (q/ESC to quit)", cv2.resize(f, (960, int(f.shape[0] * 960 / f.shape[1]))))
            k = cv2.waitKey(1) & 0xFF
            if k in (ord("q"), 27):
                break
        cv2.destroyAllWindows()
    else:
        frame = None
        for _ in range(a.frames):
            f = cam.read(1000)
            if f is not None:
                frame = f
        if frame is not None:
            ok, buf = cv2.imencode(".jpg", frame)
            buf.tofile(a.out)
            print("saved", a.out, frame.shape)
    cam.close()
