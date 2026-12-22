"""Offline build. Reads the matching V2 tree; never invokes a programmer."""
from pathlib import Path
import os, subprocess as sp, sys
os.chdir(Path(__file__).resolve().parent)
out=Path("build")
out.mkdir(exist_ok=True)
os.environ["TMP"]=os.environ["TEMP"]=str(out.resolve())
src=Path(os.environ.get("DUMMY_CORE","../../Dummy资料/1.Dummy V2任同学整理/2.Firmware/dummy-ref-core-fw"))
binpath=Path(os.environ.get("ARM_BIN","E:/APP/keil/ARM/ARMCLANG/bin"))
def run(*args):
    sp.run(list(map(str,args)),check=True)
def patch(file, changes):
    s=(src/file).read_text(encoding="utf-8-sig")
    for a,b in changes:
        assert s.count(a)==1,(file,a)
        s=s.replace(a,b)
    p=out/Path(file).name
    p.write_text(s,encoding="utf8")
    return p
def arm():
    usb="Middlewares/ST/STM32_USB_Device_Library"
    hal="Drivers/STM32F4xx_HAL_Driver"
    inc=[".","Core/Inc","Drivers/CMSIS/Include","Drivers/CMSIS/Device/ST/STM32F4xx/Include",hal+"/Inc",hal+"/Inc/Legacy",
         usb+"/Core/Inc",usb+"/Class/CDC/Inc","USB_DEVICE/App","USB_DEVICE/Target"]
    files=[src/("Core/Src/"+f+".c") for f in ("can","system_stm32f4xx","stm32f4xx_hal_msp")]
    files+=[src/hal/"Src"/("stm32f4xx_"+f+".c") for f in "hal hal_cortex hal_rcc hal_rcc_ex hal_gpio hal_pwr hal_pwr_ex hal_can hal_pcd hal_pcd_ex ll_usb".split()]
    files+=list((src/usb/"Core/Src").glob("*.c"))
    files+=[src/"USB_DEVICE/App/usb_device.c",src/"USB_DEVICE/Target/usbd_conf.c"]
    files+=[patch(usb+"/Class/CDC/Src/usbd_cdc.c",[("#include <cmsis_os.h>",""),("#include <freertos_inc.h>",""),("osSemaphoreRelease(sem_usb_tx);","")]),
        patch("USB_DEVICE/App/usbd_desc.c",[('#include "common_inc.h"','extern char serialNumberStr[13];')]),
        patch("USB_DEVICE/App/usbd_cdc_if.c",[('#include "cmsis_os.h"',''),('#include <freertos_inc.h>',''),('#include "interface_usb.hpp"','extern void usb_rx_process_packet(uint8_t*,uint32_t,uint8_t);')])]
    # Preserve ST vector table; use Arm C library startup and scatter loading.
    startup=(src/"startup/startup_stm32f405xx.s").read_text()
    pre=startup[:startup.index("/* start address")]
    end=startup[startup.index(".size  Reset_Handler"):].replace("_estack","0x20020000")
    (out/"vectors.s").write_text(pre+"""
.section .text.Reset_Handler,"ax",%progbits
.eabi_attribute 25, 1
.global Reset_Handler
.type Reset_Handler,%function
.thumb_func
Reset_Handler:
 bl SystemInit
 b __main
"""+end)
    clock=(src/"Core/Src/main.c").read_text()
    (out/"clock.c").write_text(clock[:clock.index("#include")]+ '#include "main.h"\n'+clock[clock.index("void SystemClock_Config(void)\n{"):clock.index("/* USER CODE BEGIN 4 */")])
    files += [out/"vectors.s",out/"clock.c",Path("guard.c"),Path("board.c")]
    assert 'static const bool motor_permit=false;' in Path('board.c').read_text()
    opts=["--target=arm-arm-none-eabi","-mcpu=cortex-m4","-mfpu=fpv4-sp-d16","-mfloat-abi=hard","-Oz","-ffunction-sections","-DSTM32F405xx","-DUSE_HAL_DRIVER","-DSTM32F4","-DSTM32F4xx","-I."]+["-I"+str(src/i) for i in inc]
    objs=[]
    for f in files:
        o=out/(f.stem+".o")
        run(binpath/"armclang.exe",*(opts[:5] if f.suffix==".s" else opts),"-c",f,"-o",o)
        objs.append(o)
    run(binpath/"armlink.exe","--entry=Reset_Handler","--scatter=bench.sct","--map","--list=build/locked.map",*objs,"-o",out/"J1_LOCKED.axf")
    print("ARM link OK: J1_LOCKED.axf (motor output inhibited)")
if __name__=="__main__":
    if "--arm" not in sys.argv:
        for mode in ["-O0","-O2"]:
            exe=out/("test"+mode+".exe")
            run("gcc","-std=c11",mode,"-Wall","-Wextra","-Werror","-pedantic","guard.c","tests.c","-o",exe)
            run(exe)
    if "--host" not in sys.argv: arm()


