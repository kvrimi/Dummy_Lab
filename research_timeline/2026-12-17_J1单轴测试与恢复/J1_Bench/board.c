/* REF STM32F405 bench adapter. This verification image has no live permit. */
#include "guard.h"
#include "main.h"
#include "can.h"
#include "usb_device.h"
#include "usbd_cdc_if.h"
#include <string.h>
extern PCD_HandleTypeDef hpcd_USB_OTG_FS;
void SystemClock_Config(void);
char serialNumberStr[13];
static Guard g;
// No serial command, configuration file or build flag grants this permission.
static const bool motor_permit=false;
static volatile uint8_t used, overflow;
static uint8_t packet[64];
static char answer[80];
void SysTick_Handler(void){HAL_IncTick();}
void OTG_FS_IRQHandler(void){HAL_PCD_IRQHandler(&hpcd_USB_OTG_FS);}
void Error_Handler(void){__disable_irq();for(;;){}}
void usb_rx_process_packet(uint8_t *buf,uint32_t size,uint8_t ep){
    // Native interface is never routed to a command interpreter.
    if(ep!=CDC_OUT_EP){USBD_CDC_ReceivePacket(&hUsbDeviceFS,ep);return;}
    if(used || size>sizeof packet || !size){overflow=1;return;}
    memcpy(packet,buf,size);__DMB();used=(uint8_t)size;
}
static void port(void){
    if(overflow)trip(&g,LINK);
    uint8_t length=used;
    if(!length)return;
    __DMB();
    bool reply=false;
    for(unsigned i=0;i<length;i++)reply|=byte_in(&g,HAL_GetTick(),(char)packet[i]);
    int n=reply?report(&g,HAL_GetTick(),answer,sizeof answer):0;
    __disable_irq();
    used=0;
    if(!hUsbDeviceFS.pClassData || hUsbDeviceFS.dev_state!=USBD_STATE_CONFIGURED)
        trip(&g,LINK);
    else {
        if(n>0 && (n>=(int)sizeof answer ||
           CDC_Transmit_FS((uint8_t*)answer,(uint16_t)n,CDC_OUT_EP)!=USBD_OK))
            trip(&g,LINK);
        if(USBD_CDC_ReceivePacket(&hUsbDeviceFS,CDC_OUT_EP)!=USBD_OK)trip(&g,LINK);
    }
    __enable_irq();
}
static void bus(void){
    if(HAL_CAN_GetError(&hcan1) || (CAN1->ESR & (CAN_ESR_BOFF|CAN_ESR_EPVF|CAN_ESR_EWGF)) ||
       (CAN1->RF0R & CAN_RF0R_FOVR0))trip(&g,LINK);
    if(HAL_CAN_GetRxFifoFillLevel(&hcan1,CAN_RX_FIFO0)){
        CAN_RxHeaderTypeDef h={0};Frame in={0};
        if(HAL_CAN_GetRxMessage(&hcan1,CAN_RX_FIFO0,&h,in.data)!=HAL_OK ||
           h.IDE!=CAN_ID_STD || h.RTR!=CAN_RTR_DATA)trip(&g,CAN_BAD);
        else{in.id=h.StdId;feedback(&g,HAL_GetTick(),&in,h.DLC);}
    }
    Frame f;
    if(!advance(&g,HAL_GetTick(),&f))return;
    // Independent, unconditional output gate for the offline review build.
    if(!allowed(&f,motor_permit)){trip(&g,LOCKED);return;}
    if(f.id==0x81 && HAL_CAN_GetTxMailboxesFreeLevel(&hcan1)<3)
        HAL_CAN_AbortTxRequest(&hcan1,CAN_TX_MAILBOX0|CAN_TX_MAILBOX1|CAN_TX_MAILBOX2);
    CAN_TxHeaderTypeDef tx={0};
    tx.StdId=f.id;tx.DLC=8;
    uint32_t mailbox;
    if(!HAL_CAN_GetTxMailboxesFreeLevel(&hcan1) ||
       HAL_CAN_AddTxMessage(&hcan1,&tx,f.data,&mailbox)!=HAL_OK)trip(&g,LINK);
}
int main(void){
    uint32_t hi=*(volatile uint32_t*)UID_BASE+*(volatile uint32_t*)(UID_BASE+8);
    uint32_t lo=*(volatile uint32_t*)(UID_BASE+4);
    for(int i=0;i<12;i++)
        serialNumberStr[i]="0123456789ABCDEF"[(i<8?hi>>(28-4*i):lo>>(60-4*i))&15];
    HAL_Init();HAL_RCC_DeInit();SystemClock_Config();
    init_guard(&g,motor_permit);
    MX_CAN1_Init();
    CAN_FilterTypeDef filter={0};
    filter.FilterMode=CAN_FILTERMODE_IDMASK;
    filter.FilterScale=CAN_FILTERSCALE_32BIT;
    filter.FilterActivation=ENABLE;
    filter.SlaveStartFilterBank=14;
    if(HAL_CAN_ConfigFilter(&hcan1,&filter)!=HAL_OK ||
       HAL_CAN_Start(&hcan1)!=HAL_OK)Error_Handler();
    MX_USB_DEVICE_Init();
    for(;;){bus();port();}
}
