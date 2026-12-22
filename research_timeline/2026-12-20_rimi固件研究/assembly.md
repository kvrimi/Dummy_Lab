# 经济款 BIN 反汇编摘录

文件 `Core-STM32F4-fw_inverse3_v3.bin`，共 337816 字节。

SHA-256 `488e3282b543ed72c6a0604a16014183c3b7aa94c2ec6ba6d85901e60cb0f8db`

来自本地文件的 Thumb 指令。每行依次为文件偏移、原始字节、指令和可选注释。跳转标号也按文件偏移显示，RAM 地址保留原值。中文解释和章节名由阅读者添加。偏移只适用于上述文件。

初读推荐从第 10 节开始，配合 [feedback.hpp](feedback.hpp) 第 33 行。

## 1　初值与三份拷贝

```text
11558   2d e9 f0 4f   push.w       {r4, r5, r6, r7, r8, sb, sl, fp, lr}
1155C   04 46         mov          r4, r0
1155E   00 23         movs         r3, #0
11560   2d ed 02 8b   vpush        {d8}
11564   63 60         str          r3, [r4, #4]
11566   63 61         str          r3, [r4, #0x14]
11568   23 62         str          r3, [r4, #0x20]
1156A   63 62         str          r3, [r4, #0x24]
1156C   a3 62         str          r3, [r4, #0x28]
1156E   a1 4b         ldr          r3, [pc, #0x284]             ; 常量池 117F4 → 5
11570   a3 64         str          r3, [r4, #0x48]
11572   df ed a1 8a   vldr         s17, [pc, #0x284]            ; 常量池 117F8 → 180  180°
11576   a1 4d         ldr          r5, [pc, #0x284]             ; 常量池 117FC → 80
11578   a1 4b         ldr          r3, [pc, #0x284]             ; 常量池 11800 → -75  −75°
1157A   a2 4a         ldr          r2, [pc, #0x288]             ; 常量池 11804 → 200
1157C   e5 62         str          r5, [r4, #0x2c]
1157E   a3 61         str          r3, [r4, #0x18]
11580   00 25         movs         r5, #0
11582   a1 48         ldr          r0, [pc, #0x284]             ; 常量池 11808 → 100
11584   a1 4b         ldr          r3, [pc, #0x284]             ; 常量池 1180C → 150
11586   60 63         str          r0, [r4, #0x34]
11588   b7 ee 00 8a   vmov.f32     s16, #1.000000e+00
1158C   e0 64         str          r0, [r4, #0x4c]
1158E   a2 63         str          r2, [r4, #0x38]
11590   e2 63         str          r2, [r4, #0x3c]
11592   22 64         str          r2, [r4, #0x40]
11594   62 64         str          r2, [r4, #0x44]
11596   25 72         strb         r5, [r4, #8]
11598   c4 ed 07 8a   vstr         s17, [r4, #0x1c]
1159C   23 63         str          r3, [r4, #0x30]
1159E   84 ed 03 8a   vstr         s16, [r4, #0xc]
115A2   84 ed 04 8a   vstr         s16, [r4, #0x10]
115A6   04 f1 14 0c   add.w        ip, r4, #0x14
115AA   0e 46         mov          r6, r1
115AC   e3 46         mov          fp, ip
115AE   e2 46         mov          sl, ip
115B0   bc e8 0f 00   ldm.w        ip!, {r0, r1, r2, r3}
115B4   4f f0 02 09   mov.w        sb, #2
115B8   04 f1 54 08   add.w        r8, r4, #0x54                ; 当前角数组
115BC   24 60         str          r4, [r4]
115BE   84 f8 50 90   strb.w       sb, [r4, #0x50]
115C2   a8 e8 0f 00   stm.w        r8!, {r0, r1, r2, r3}
115C6   9c e8 03 00   ldm.w        ip, {r0, r1}
115CA   88 e8 03 00   stm.w        r8, {r0, r1}
115CE   bb e8 0f 00   ldm.w        fp!, {r0, r1, r2, r3}
115D2   04 f1 6c 07   add.w        r7, r4, #0x6c                ; 目标角数组
115D6   0f c7         stm          r7!, {r0, r1, r2, r3}
115D8   9c e8 03 00   ldm.w        ip, {r0, r1}
115DC   87 e8 03 00   stm.w        r7, {r0, r1}
115E0   ba e8 0f 00   ldm.w        sl!, {r0, r1, r2, r3}
115E4   04 f1 84 0e   add.w        lr, r4, #0x84                ; 初始角数组
115E8   ae e8 0f 00   stm.w        lr!, {r0, r1, r2, r3}
115EC   9c e8 03 00   ldm.w        ip, {r0, r1}
115F0   83 b0         sub          sp, #0xc
115F2   8e e8 03 00   stm.w        lr, {r0, r1}
```

## 2　J1 至 J6 构造调用

```text
1169A   32 23         movs         r3, #0x32
1169C   00 93         str          r3, [sp]
1169E   df ed 5d 0a   vldr         s1, [pc, #0x174]             ; 常量池 11814 → 170
116A2   9f ed 5d 0a   vldr         s0, [pc, #0x174]             ; 常量池 11818 → -170
116A6   2b 46         mov          r3, r5
116A8   01 22         movs         r2, #1
116AA   31 46         mov          r1, r6
116AC   05 46         mov          r5, r0
116AE   fe f7 55 f9   bl           #0xf95c
116B2   c4 f8 e4 50   str.w        r5, [r4, #0xe4]
116B6   40 20         movs         r0, #0x40
116B8   10 f0 56 fe   bl           #0x22368
116BC   32 23         movs         r3, #0x32
116BE   00 93         str          r3, [sp]
116C0   df ed 56 0a   vldr         s1, [pc, #0x158]             ; 常量池 1181C → 90
116C4   9f ed 56 0a   vldr         s0, [pc, #0x158]             ; 常量池 11820 → -75
116C8   01 23         movs         r3, #1
116CA   4a 46         mov          r2, sb
116CC   31 46         mov          r1, r6
116CE   05 46         mov          r5, r0
116D0   fe f7 44 f9   bl           #0xf95c
116D4   c4 f8 e8 50   str.w        r5, [r4, #0xe8]
116D8   40 20         movs         r0, #0x40
116DA   10 f0 45 fe   bl           #0x22368
116DE   32 23         movs         r3, #0x32                    ; 0x32 即十进制 50
116E0   00 93         str          r3, [sp]
116E2   9f ed 50 0a   vldr         s0, [pc, #0x140]             ; 常量池 11824 → 35
116E6   f0 ee 68 0a   vmov.f32     s1, s17
116EA   00 23         movs         r3, #0                       ; J3 的换算不取反
116EC   03 22         movs         r2, #3                       ; 节点 3
116EE   31 46         mov          r1, r6
116F0   05 46         mov          r5, r0
116F2   fe f7 33 f9   bl           #0xf95c
116F6   c4 f8 ec 50   str.w        r5, [r4, #0xec]
116FA   40 20         movs         r0, #0x40
116FC   10 f0 34 fe   bl           #0x22368
11700   32 23         movs         r3, #0x32
11702   00 93         str          r3, [sp]
11704   9f ed 42 0a   vldr         s0, [pc, #0x108]             ; 常量池 11810 → -180
11708   f0 ee 68 0a   vmov.f32     s1, s17
1170C   01 23         movs         r3, #1
1170E   04 22         movs         r2, #4
11710   31 46         mov          r1, r6
11712   05 46         mov          r5, r0
11714   fe f7 22 f9   bl           #0xf95c
11718   c4 f8 f0 50   str.w        r5, [r4, #0xf0]
1171C   40 20         movs         r0, #0x40
1171E   10 f0 23 fe   bl           #0x22368
11722   32 23         movs         r3, #0x32
11724   00 93         str          r3, [sp]
11726   df ed 40 0a   vldr         s1, [pc, #0x100]             ; 常量池 11828 → 120
1172A   9f ed 40 0a   vldr         s0, [pc, #0x100]             ; 常量池 1182C → -120
1172E   01 23         movs         r3, #1                       ; J5 取反
11730   05 22         movs         r2, #5
11732   31 46         mov          r1, r6
11734   05 46         mov          r5, r0
11736   fe f7 11 f9   bl           #0xf95c
1173A   c4 f8 f4 50   str.w        r5, [r4, #0xf4]
1173E   40 20         movs         r0, #0x40
11740   10 f0 12 fe   bl           #0x22368
11744   01 23         movs         r3, #1                       ; J6 的减速参数为 1
11746   00 93         str          r3, [sp]
11748   df ed 39 0a   vldr         s1, [pc, #0xe4]              ; 常量池 11830 → 720
1174C   9f ed 39 0a   vldr         s0, [pc, #0xe4]              ; 常量池 11834 → -720
11750   00 23         movs         r3, #0
11752   06 22         movs         r2, #6
11754   31 46         mov          r1, r6
11756   05 46         mov          r5, r0
11758   fe f7 00 f9   bl           #0xf95c
1175C   c4 f8 f8 50   str.w        r5, [r4, #0xf8]
```

## 3　六个几何参数

```text
11796   df ed 2a 2a   vldr         s5, [pc, #0xa8]              ; 常量池 11840 → 0.0625
1179A   9f ed 2a 2a   vldr         s4, [pc, #0xa8]              ; 常量池 11844 → 0.052
1179E   df ed 2a 1a   vldr         s3, [pc, #0xa8]              ; 常量池 11848 → 0.117
117A2   9f ed 2a 1a   vldr         s2, [pc, #0xa8]              ; 常量池 1184C → 0.146
117A6   df ed 2a 0a   vldr         s1, [pc, #0xa8]              ; 常量池 11850 → 0.035
117AA   9f ed 2a 0a   vldr         s0, [pc, #0xa8]              ; 常量池 11854 → 0.134
117AE   05 46         mov          r5, r0
117B0   fe f7 3a fb   bl           #0xfe28
```

## 4　电机对象的字段布局

```text
0F95C   10 b4         push         {r4}
0F95E   9d f8 04 40   ldrb.w       r4, [sp, #4]
0F962   02 71         strb         r2, [r0, #4]
0F964   00 22         movs         r2, #0
0F966   c1 61         str          r1, [r0, #0x1c]
0F968   82 60         str          r2, [r0, #8]
0F96A   03 76         strb         r3, [r0, #0x18]              ; 方向字节
0F96C   00 22         movs         r2, #0
0F96E   02 23         movs         r3, #2
0F970   44 76         strb         r4, [r0, #0x19]              ; 减速比字节
0F972   08 21         movs         r1, #8
0F974   4f f4 48 44   mov.w        r4, #0xc800
0F978   04 60         str          r4, [r0]
0F97A   c0 e9 0a 22   strd         r2, r2, [r0, #0x28]
0F97E   c0 e9 0c 22   strd         r2, r2, [r0, #0x30]
0F982   c0 e9 0e 12   strd         r1, r2, [r0, #0x38]
0F986   5d f8 04 4b   ldr          r4, [sp], #4
0F98A   c0 ed 03 0a   vstr         s1, [r0, #0xc]
0F98E   80 ed 04 0a   vstr         s0, [r0, #0x10]
```

## 5　周期循环及两条路径

```text
13258   70 b5         push         {r4, r5, r6, lr}
1325A   1a 4c         ldr          r4, [pc, #0x68]              ; 常量池 132C4 → 0x200035a8
1325C   84 b0         sub          sp, #0x10
1325E   04 f1 78 06   add.w        r6, r4, #0x78
13262   04 f1 6c 05   add.w        r5, r4, #0x6c
13266   4f f0 ff 31   mov.w        r1, #-1
1326A   01 20         movs         r0, #1
1326C   fc f7 c2 f8   bl           #0xf3f4                      ; 结合参考线程推断为等待通知
13270   20 46         mov          r0, r4
13272   ff f7 ff f8   bl           #0x12474
13276   e8 b1         cbz          r0, #0x132b4                 ; 标志为零时跳转到查询路径
13278   94 f8 dd 30   ldrb.w       r3, [r4, #0xdd]
1327C   03 2b         cmp          r3, #3
1327E   0e d8         bhi          #0x1329e
13280   00 2b         cmp          r3, #0
13282   f0 d0         beq          #0x13266
13284   96 e8 07 00   ldm.w        r6, {r0, r1, r2}
13288   8d e8 07 00   stm.w        sp, {r0, r1, r2}
1328C   20 46         mov          r0, r4
1328E   95 e8 0e 00   ldm.w        r5, {r1, r2, r3}
13292   fe f7 9b fb   bl           #0x119cc
13296   20 46         mov          r0, r4
13298   ff f7 ca f8   bl           #0x12430
1329C   e3 e7         b            #0x13266
1329E   04 2b         cmp          r3, #4
132A0   4f f0 0a 01   mov.w        r1, #0xa
132A4   20 46         mov          r0, r4
132A6   de d1         bne          #0x13266
132A8   ff f7 9e fc   bl           #0x12be8
132AC   20 46         mov          r0, r4
132AE   ff f7 bf f8   bl           #0x12430
132B2   d8 e7         b            #0x13266
132B4   20 46         mov          r0, r4
132B6   fe f7 95 fe   bl           #0x11fe4                     ; 请求位置
132BA   20 46         mov          r0, r4
132BC   ff f7 b8 f8   bl           #0x12430                     ; 通过现有缓存求位姿
132C0   d1 e7         b            #0x13266
```

## 6　取主控内部状态标志

```text
12474   90 f8 70 01   ldrb.w       r0, [r0, #0x170]
12478   70 47         bx           lr
```

## 7　通过公共电机对象查询

```text
11FE4   d0 f8 e0 00   ldr.w        r0, [r0, #0xe0]
11FE8   fd f7 9e be   b.w          #0xfd28
```

## 8　组装查询标识符

```text
0FD28   10 b5         push         {r4, lr}
0FD2A   03 79         ldrb         r3, [r0, #4]
0FD2C   04 46         mov          r4, r0
0FD2E   db 01         lsls         r3, r3, #7                   ; 节点号左移 7 位
0FD30   43 f0 23 03   orr          r3, r3, #0x23                ; 低 7 位写入 0x23
0FD34   c0 69         ldr          r0, [r0, #0x1c]
0FD36   a3 62         str          r3, [r4, #0x28]
0FD38   f3 f7 b4 f9   bl           #0x30a4
0FD3C   04 f1 28 02   add.w        r2, r4, #0x28
0FD40   04 f1 20 01   add.w        r1, r4, #0x20
0FD44   bd e8 10 40   pop.w        {r4, lr}
0FD48   f3 f7 b0 bb   b.w          #0x34ac
```

## 9　CAN 数据分派

```text
14628   03 f0 7f 01   and          r1, r3, #0x7f                ; 取低 7 位作为消息类型
1462C   23 29         cmp          r1, #0x23
1462E   4f ea d3 13   lsr.w        r3, r3, #7                   ; 右移后得到节点号
14632   12 d0         beq          #0x1465a
14634   25 29         cmp          r1, #0x25
14636   04 d0         beq          #0x14642
14638   bd e8 08 40   pop.w        {r3, lr}
1463C   11 48         ldr          r0, [pc, #0x44]              ; 常量池 14684 → 0x200035a8
1463E   fd f7 d5 bc   b.w          #0x11fec
14642   db b2         uxtb         r3, r3
14644   0f 49         ldr          r1, [pc, #0x3c]              ; 常量池 14684 → 0x200035a8
14646   12 68         ldr          r2, [r2]
14648   0e 48         ldr          r0, [pc, #0x38]              ; 常量池 14684 → 0x200035a8
1464A   38 33         adds         r3, #0x38
1464C   51 f8 23 30   ldr.w        r3, [r1, r3, lsl #2]
14650   5a 61         str          r2, [r3, #0x14]
14652   bd e8 08 40   pop.w        {r3, lr}
14656   fd f7 c9 bc   b.w          #0x11fec
1465A   11 79         ldrb         r1, [r2, #4]                 ; 取第 5 字节
1465C   09 48         ldr          r0, [pc, #0x24]              ; 常量池 14684 → 0x200035a8
1465E   92 ed 00 0a   vldr         s0, [r2]                     ; 读取前 4 字节为 float
14662   db b2         uxtb         r3, r3
14664   38 33         adds         r3, #0x38
14666   00 39         subs         r1, #0
14668   50 f8 23 00   ldr.w        r0, [r0, r3, lsl #2]
1466C   18 bf         it           ne
1466E   01 21         movne        r1, #1
14670   fb f7 6c fb   bl           #0xfd4c                      ; 调用相对角换算
14674   bd e8 08 40   pop.w        {r3, lr}
14678   02 48         ldr          r0, [pc, #8]                 ; 常量池 14684 → 0x200035a8
1467A   fd f7 b7 bc   b.w          #0x11fec                     ; 刷新六轴数组
```

## 10　圈数换算相对角

```text
0FD4C   43 7e         ldrb         r3, [r0, #0x19]              ; 读取减速参数
0FD4E   df ed 09 6a   vldr         s13, [pc, #0x24]             ; 常量池 0FD74 → 360
0FD52   81 76         strb         r1, [r0, #0x1a]              ; 保存状态字节
0FD54   07 ee 10 3a   vmov         s14, r3
0FD58   b8 ee 47 7a   vcvt.f32.u32 s14, s14
0FD5C   03 7e         ldrb         r3, [r0, #0x18]              ; 读取方向位
0FD5E   c0 ee 07 7a   vdiv.f32     s15, s0, s14                 ; 圈数除以减速参数
0FD62   67 ee a6 7a   vmul.f32     s15, s15, s13                ; 再乘 360
0FD66   0b b1         cbz          r3, #0xfd6c                  ; 方向位为 0 就跳过取负
0FD68   f1 ee 67 7a   vneg.f32     s15, s15                     ; 取负
0FD6C   c0 ed 02 7a   vstr         s15, [r0, #8]                ; 保存相对角
0FD70   70 47         bx           lr
```

## 11　回写六个关节角

```text
11FEC   d0 f8 e4 30   ldr.w        r3, [r0, #0xe4]
11FF0   d0 ed 21 7a   vldr         s15, [r0, #0x84]             ; J1 初值
11FF4   93 ed 02 7a   vldr         s14, [r3, #8]                ; J1 相对角
11FF8   9b 7e         ldrb         r3, [r3, #0x1a]
11FFA   01 2b         cmp          r3, #1
11FFC   90 f8 dc 30   ldrb.w       r3, [r0, #0xdc]
12000   77 ee 87 7a   vadd.f32     s15, s15, s14                ; 相加
12004   14 bf         ite          ne
12006   03 f0 fd 03   andne        r3, r3, #0xfd
1200A   43 f0 02 03   orreq        r3, r3, #2
1200E   80 f8 dc 30   strb.w       r3, [r0, #0xdc]
12012   d0 f8 e8 30   ldr.w        r3, [r0, #0xe8]
12016   c0 ed 15 7a   vstr         s15, [r0, #0x54]             ; 写入 J1 缓存
1201A   d3 ed 02 7a   vldr         s15, [r3, #8]
1201E   9b 7e         ldrb         r3, [r3, #0x1a]
12020   90 ed 22 7a   vldr         s14, [r0, #0x88]
12024   01 2b         cmp          r3, #1
12026   90 f8 dc 30   ldrb.w       r3, [r0, #0xdc]
1202A   77 ee 87 7a   vadd.f32     s15, s15, s14
1202E   14 bf         ite          ne
12030   03 f0 fb 03   andne        r3, r3, #0xfb
12034   43 f0 04 03   orreq        r3, r3, #4
12038   80 f8 dc 30   strb.w       r3, [r0, #0xdc]
1203C   d0 f8 ec 30   ldr.w        r3, [r0, #0xec]
12040   c0 ed 16 7a   vstr         s15, [r0, #0x58]
12044   d3 ed 02 7a   vldr         s15, [r3, #8]
12048   9b 7e         ldrb         r3, [r3, #0x1a]
1204A   90 ed 23 7a   vldr         s14, [r0, #0x8c]
1204E   01 2b         cmp          r3, #1
12050   90 f8 dc 30   ldrb.w       r3, [r0, #0xdc]
12054   77 ee 87 7a   vadd.f32     s15, s15, s14
12058   14 bf         ite          ne
1205A   03 f0 f7 03   andne        r3, r3, #0xf7
1205E   43 f0 08 03   orreq        r3, r3, #8
12062   80 f8 dc 30   strb.w       r3, [r0, #0xdc]
12066   d0 f8 f0 30   ldr.w        r3, [r0, #0xf0]
1206A   c0 ed 17 7a   vstr         s15, [r0, #0x5c]
1206E   d3 ed 02 7a   vldr         s15, [r3, #8]
12072   9b 7e         ldrb         r3, [r3, #0x1a]
12074   90 ed 24 7a   vldr         s14, [r0, #0x90]
12078   01 2b         cmp          r3, #1
1207A   90 f8 dc 30   ldrb.w       r3, [r0, #0xdc]
1207E   77 ee 87 7a   vadd.f32     s15, s15, s14
12082   14 bf         ite          ne
12084   03 f0 ef 03   andne        r3, r3, #0xef
12088   43 f0 10 03   orreq        r3, r3, #0x10
1208C   80 f8 dc 30   strb.w       r3, [r0, #0xdc]
12090   d0 f8 f4 30   ldr.w        r3, [r0, #0xf4]
12094   c0 ed 18 7a   vstr         s15, [r0, #0x60]
12098   90 ed 25 7a   vldr         s14, [r0, #0x94]
1209C   d3 ed 02 7a   vldr         s15, [r3, #8]
120A0   9b 7e         ldrb         r3, [r3, #0x1a]
120A2   77 ee 87 7a   vadd.f32     s15, s15, s14
120A6   01 2b         cmp          r3, #1
120A8   c0 ed 19 7a   vstr         s15, [r0, #0x64]
120AC   90 f8 dc 30   ldrb.w       r3, [r0, #0xdc]
120B0   90 ed 26 7a   vldr         s14, [r0, #0x98]
120B4   14 bf         ite          ne
120B6   03 f0 df 03   andne        r3, r3, #0xdf
120BA   43 f0 20 03   orreq        r3, r3, #0x20
120BE   80 f8 dc 30   strb.w       r3, [r0, #0xdc]
120C2   d0 f8 f8 30   ldr.w        r3, [r0, #0xf8]
120C6   d3 ed 02 7a   vldr         s15, [r3, #8]
120CA   9b 7e         ldrb         r3, [r3, #0x1a]
120CC   01 2b         cmp          r3, #1
120CE   90 f8 dc 30   ldrb.w       r3, [r0, #0xdc]
120D2   77 ee 87 7a   vadd.f32     s15, s15, s14
120D6   0c bf         ite          eq
120D8   43 f0 40 03   orreq        r3, r3, #0x40
120DC   03 f0 bf 03   andne        r3, r3, #0xbf
120E0   c0 ed 1a 7a   vstr         s15, [r0, #0x68]             ; 写入 J6 缓存
120E4   80 f8 dc 30   strb.w       r3, [r0, #0xdc]
120E8   70 47         bx           lr
```

## 12　读取关节缓存

```text
14066   8e 49         ldr          r1, [pc, #0x238]             ; 常量池 142A0 → b'GETJPOS'
14068   03 f8 06 80   strb.w       r8, [r3, r6]
1406C   42 46         mov          r2, r8
1406E   07 23         movs         r3, #7
14070   0c a8         add          r0, sp, #0x30
14072   0e f0 05 fe   bl           #0x22c80
14076   01 30         adds         r0, #1
14078   00 f0 b0 80   beq.w        #0x141dc
1407C   89 4d         ldr          r5, [pc, #0x224]             ; 常量池 142A4 → 0x200035a8
1407E   a8 6e         ldr          r0, [r5, #0x68]
14080   ec f7 02 fa   bl           #0x488
14084   cd e9 0a 01   strd         r0, r1, [sp, #0x28]
14088   68 6e         ldr          r0, [r5, #0x64]
1408A   ec f7 fd f9   bl           #0x488
1408E   cd e9 08 01   strd         r0, r1, [sp, #0x20]
14092   28 6e         ldr          r0, [r5, #0x60]
14094   ec f7 f8 f9   bl           #0x488
14098   cd e9 06 01   strd         r0, r1, [sp, #0x18]
1409C   e8 6d         ldr          r0, [r5, #0x5c]
1409E   ec f7 f3 f9   bl           #0x488
140A2   cd e9 04 01   strd         r0, r1, [sp, #0x10]
140A6   a8 6d         ldr          r0, [r5, #0x58]
140A8   ec f7 ee f9   bl           #0x488
140AC   cd e9 02 01   strd         r0, r1, [sp, #8]
140B0   68 6d         ldr          r0, [r5, #0x54]              ; 取 J1 缓存
140B2   ec f7 e9 f9   bl           #0x488
140B6   7c 4a         ldr          r2, [pc, #0x1f0]             ; 常量池 142A8 → b'ok %.2f %.2f %.2f %.2f %.2f %.2f'
140B8   cd e9 00 01   strd         r0, r1, [sp]
140BC   40 21         movs         r1, #0x40
140BE   12 a8         add          r0, sp, #0x48
140C0   1d f0 5a f9   bl           #0x31378
140C4   02 46         mov          r2, r0
140C6   20 68         ldr          r0, [r4]
140C8   43 46         mov          r3, r8
140CA   05 68         ldr          r5, [r0]
140CC   12 a9         add          r1, sp, #0x48
140CE   20 46         mov          r0, r4
140D0   a8 47         blx          r5
140D2   22 68         ldr          r2, [r4]
140D4   43 46         mov          r3, r8
140D6   15 68         ldr          r5, [r2]
140D8   70 49         ldr          r1, [pc, #0x1c0]             ; 常量池 1429C → b'\r\n'
140DA   20 46         mov          r0, r4
140DC   02 22         movs         r2, #2
140DE   a8 47         blx          r5
```

## 13　读取位姿

```text
141DC   35 49         ldr          r1, [pc, #0xd4]              ; 常量池 142B4 → b'GETLPOS'
141DE   07 23         movs         r3, #7
141E0   42 46         mov          r2, r8
141E2   0c a8         add          r0, sp, #0x30
141E4   0e f0 4c fd   bl           #0x22c80
141E8   01 30         adds         r0, #1
141EA   7c d0         beq          #0x142e6
141EC   2d 48         ldr          r0, [pc, #0xb4]              ; 常量池 142A4 → 0x200035a8
141EE   fe f7 1f f9   bl           #0x12430                     ; 取位姿前先计算
141F2   2c 4d         ldr          r5, [pc, #0xb0]              ; 常量池 142A4 → 0x200035a8
141F4   d5 f8 b0 00   ldr.w        r0, [r5, #0xb0]
141F8   ec f7 46 f9   bl           #0x488
141FC   cd e9 0a 01   strd         r0, r1, [sp, #0x28]
14200   d5 f8 ac 00   ldr.w        r0, [r5, #0xac]
14204   ec f7 40 f9   bl           #0x488
14208   cd e9 08 01   strd         r0, r1, [sp, #0x20]
1420C   d5 f8 a8 00   ldr.w        r0, [r5, #0xa8]
14210   ec f7 3a f9   bl           #0x488
14214   cd e9 06 01   strd         r0, r1, [sp, #0x18]
14218   d5 f8 a4 00   ldr.w        r0, [r5, #0xa4]
1421C   ec f7 34 f9   bl           #0x488
14220   cd e9 04 01   strd         r0, r1, [sp, #0x10]
14224   d5 f8 a0 00   ldr.w        r0, [r5, #0xa0]
14228   ec f7 2e f9   bl           #0x488
1422C   cd e9 02 01   strd         r0, r1, [sp, #8]
14230   d5 f8 9c 00   ldr.w        r0, [r5, #0x9c]
14234   ec f7 28 f9   bl           #0x488
14238   1b 4a         ldr          r2, [pc, #0x6c]              ; 常量池 142A8 → b'ok %.2f %.2f %.2f %.2f %.2f %.2f'
1423A   cd e9 00 01   strd         r0, r1, [sp]
1423E   40 21         movs         r1, #0x40
14240   22 a8         add          r0, sp, #0x88
14242   1d f0 99 f8   bl           #0x31378
14246   22 a9         add          r1, sp, #0x88
14248   02 46         mov          r2, r0
1424A   23 68         ldr          r3, [r4]
1424C   20 46         mov          r0, r4
1424E   1d 68         ldr          r5, [r3]
14250   00 23         movs         r3, #0
14252   a8 47         blx          r5
14254   22 68         ldr          r2, [r4]
14256   00 23         movs         r3, #0
```

## 14　调用正解与单位换算

```text
12430   10 b5         push         {r4, lr}
12432   04 46         mov          r4, r0
12434   00 f1 9c 02   add.w        r2, r0, #0x9c                ; 输出位姿地址
12438   04 f1 54 01   add.w        r1, r4, #0x54                ; 输入关节缓存地址
1243C   d0 f8 6c 01   ldr.w        r0, [r0, #0x16c]
12440   fd f7 8a fd   bl           #0xff58                      ; 调用正解
12444   9f ed 0a 6a   vldr         s12, [pc, #0x28]             ; 常量池 12470 → 1000  米换毫米
12448   d4 ed 27 6a   vldr         s13, [r4, #0x9c]
1244C   94 ed 28 7a   vldr         s14, [r4, #0xa0]
12450   d4 ed 29 7a   vldr         s15, [r4, #0xa4]
12454   66 ee 86 6a   vmul.f32     s13, s13, s12
12458   27 ee 06 7a   vmul.f32     s14, s14, s12
1245C   67 ee 86 7a   vmul.f32     s15, s15, s12
12460   c4 ed 27 6a   vstr         s13, [r4, #0x9c]
12464   84 ed 28 7a   vstr         s14, [r4, #0xa0]
12468   c4 ed 29 7a   vstr         s15, [r4, #0xa4]
1246C   10 bd         pop          {r4, pc}
1246E   00 bf         nop
```

## 15　构造运动学参数表与向量

```text
0FE28   30 b5         push         {r4, r5, lr}
0FE2A   2d ed 06 8b   vpush        {d8, d9, d10}
0FE2E   46 4b         ldr          r3, [pc, #0x118]             ; 常量池 0FF48 → 57.29578
0FE30   80 ed 01 0a   vstr         s0, [r0, #4]
0FE34   a5 b0         sub          sp, #0x94
0FE36   60 25         movs         r5, #0x60
0FE38   04 46         mov          r4, r0
0FE3A   c0 ed 02 0a   vstr         s1, [r0, #8]
0FE3E   80 ed 03 1a   vstr         s2, [r0, #0xc]
0FE42   c0 ed 04 1a   vstr         s3, [r0, #0x10]
0FE46   80 ed 05 2a   vstr         s4, [r0, #0x14]
0FE4A   c0 ed 06 2a   vstr         s5, [r0, #0x18]
0FE4E   2a 46         mov          r2, r5
0FE50   03 60         str          r3, [r0]
0FE52   00 21         movs         r1, #0
0FE54   0c a8         add          r0, sp, #0x30
0FE56   f0 ee 41 8a   vmov.f32     s17, s2
0FE5A   b0 ee 61 9a   vmov.f32     s18, s3
0FE5E   b0 ee 42 8a   vmov.f32     s16, s4
0FE62   f0 ee 40 9a   vmov.f32     s19, s0
0FE66   f0 ee 60 aa   vmov.f32     s21, s1
0FE6A   b0 ee 62 aa   vmov.f32     s20, s5
0FE6E   1f f0 c7 fe   bl           #0x2fc00
0FE72   36 48         ldr          r0, [pc, #0xd8]              ; 常量池 0FF4C → -1.570796
0FE74   36 4b         ldr          r3, [pc, #0xd8]              ; 常量池 0FF50 → 1.570796
0FE76   0f 90         str          r0, [sp, #0x3c]
0FE78   2a 46         mov          r2, r5
0FE7A   0c a9         add          r1, sp, #0x30
0FE7C   10 90         str          r0, [sp, #0x40]
0FE7E   1b 90         str          r0, [sp, #0x6c]
0FE80   04 f1 1c 00   add.w        r0, r4, #0x1c
0FE84   14 93         str          r3, [sp, #0x50]
0FE86   17 93         str          r3, [sp, #0x5c]
0FE88   1f 93         str          r3, [sp, #0x7c]
0FE8A   cd ed 0d 9a   vstr         s19, [sp, #0x34]
0FE8E   8d ed 15 8a   vstr         s16, [sp, #0x54]
0FE92   cd ed 0e aa   vstr         s21, [sp, #0x38]
0FE96   cd ed 12 8a   vstr         s17, [sp, #0x48]
0FE9A   8d ed 19 9a   vstr         s18, [sp, #0x64]
0FE9E   8d ed 21 aa   vstr         s20, [sp, #0x84]
0FEA2   f1 ee 69 9a   vneg.f32     s19, s19
0FEA6   f1 f7 2b f9   bl           #0x1100
0FEAA   00 23         movs         r3, #0
0FEAC   02 93         str          r3, [sp, #8]
0FEAE   cd ed 00 aa   vstr         s21, [sp]
0FEB2   cd ed 01 9a   vstr         s19, [sp, #4]
0FEB6   ec 46         mov          ip, sp
0FEB8   bc e8 07 00   ldm.w        ip!, {r0, r1, r2}
0FEBC   04 93         str          r3, [sp, #0x10]
0FEBE   05 93         str          r3, [sp, #0x14]
0FEC0   cd ed 03 8a   vstr         s17, [sp, #0xc]
0FEC4   e6 46         mov          lr, ip
0FEC6   e0 67         str          r0, [r4, #0x7c]
0FEC8   c4 f8 80 10   str.w        r1, [r4, #0x80]
0FECC   c4 f8 84 20   str.w        r2, [r4, #0x84]
0FED0   be e8 07 00   ldm.w        lr!, {r0, r1, r2}
0FED4   f1 ee 48 7a   vneg.f32     s15, s16
0FED8   07 93         str          r3, [sp, #0x1c]
0FEDA   cd ed 06 7a   vstr         s15, [sp, #0x18]
0FEDE   8d ed 08 9a   vstr         s18, [sp, #0x20]
0FEE2   0d f1 18 0c   add.w        ip, sp, #0x18                ; 肘到腕向量所在位置
0FEE6   c4 f8 88 00   str.w        r0, [r4, #0x88]
0FEEA   c4 f8 8c 10   str.w        r1, [r4, #0x8c]
0FEEE   c4 f8 90 20   str.w        r2, [r4, #0x90]
0FEF2   bc e8 07 00   ldm.w        ip!, {r0, r1, r2}
0FEF6   cd e9 09 33   strd         r3, r3, [sp, #0x24]
0FEFA   8d ed 0b aa   vstr         s20, [sp, #0x2c]
0FEFE   09 ab         add          r3, sp, #0x24
0FF00   28 ee 08 8a   vmul.f32     s16, s16, s16
0FF04   c4 f8 94 00   str.w        r0, [r4, #0x94]
0FF08   c4 f8 98 10   str.w        r1, [r4, #0x98]
0FF0C   c4 f8 9c 20   str.w        r2, [r4, #0x9c]
0FF10   07 cb         ldm          r3!, {r0, r1, r2}
0FF12   a9 ee 09 8a   vfma.f32     s16, s18, s18
0FF16   c4 f8 a0 00   str.w        r0, [r4, #0xa0]
0FF1A   20 46         mov          r0, r4
0FF1C   df ed 0d 7a   vldr         s15, [pc, #0x34]             ; 常量池 0FF54 → 0x0
0FF20   c4 f8 a4 10   str.w        r1, [r4, #0xa4]
0FF24   28 ee a8 7a   vmul.f32     s14, s17, s17
0FF28   c4 f8 a8 20   str.w        r2, [r4, #0xa8]
0FF2C   84 ed 2b 7a   vstr         s14, [r4, #0xac]
0FF30   c4 ed 2c 8a   vstr         s17, [r4, #0xb0]
0FF34   84 ed 2d 8a   vstr         s16, [r4, #0xb4]
0FF38   c4 ed 2e 7a   vstr         s15, [r4, #0xb8]
0FF3C   c4 ed 2f 7a   vstr         s15, [r4, #0xbc]
0FF40   25 b0         add          sp, #0x94
0FF42   bd ec 06 8b   vpop         {d8, d9, d10}
0FF46   30 bd         pop          {r4, r5, pc}
```
