
build/matmul_autovec.o:	file format mach-o arm64

Disassembly of section __TEXT,__text:

0000000000000000 <ltmp0>:
       0: a9bd57f6     	stp	x22, x21, [sp, #-0x30]!
       4: a9014ff4     	stp	x20, x19, [sp, #0x10]
       8: a9027bfd     	stp	x29, x30, [sp, #0x20]
       c: 910083fd     	add	x29, sp, #0x20
      10: aa0203f4     	mov	x20, x2
      14: aa0103f5     	mov	x21, x1
      18: aa0003f3     	mov	x19, x0
      1c: aa0203e0     	mov	x0, x2
      20: 52a01201     	mov	w1, #0x900000           ; =9437184
      24: 94000000     	bl	0x24 <ltmp0+0x24>
      28: d2800008     	mov	x8, #0x0                ; =0
      2c: 910082a9     	add	x9, x21, #0x20
      30: 9100828a     	add	x10, x20, #0x20
      34: 5283000b     	mov	w11, #0x1800            ; =6144
      38: d280000c     	mov	x12, #0x0               ; =0
      3c: 9b0b4d0d     	madd	x13, x8, x11, x19
      40: aa0903ee     	mov	x14, x9
      44: bc6c79a0     	ldr	s0, [x13, x12, lsl #2]
      48: aa0a03ef     	mov	x15, x10
      4c: aa0e03f0     	mov	x16, x14
      50: 5280c011     	mov	w17, #0x600             ; =1536
      54: ad7f0a01     	ldp	q1, q2, [x16, #-0x20]
      58: acc21203     	ldp	q3, q4, [x16], #0x40
      5c: ad7f19e5     	ldp	q5, q6, [x15, #-0x20]
      60: ad4041e7     	ldp	q7, q16, [x15]
      64: 4f801025     	fmla.4s	v5, v1, v0[0]
      68: 4f801046     	fmla.4s	v6, v2, v0[0]
      6c: 4f801067     	fmla.4s	v7, v3, v0[0]
      70: 4f801090     	fmla.4s	v16, v4, v0[0]
      74: ad3f19e5     	stp	q5, q6, [x15, #-0x20]
      78: ac8241e7     	stp	q7, q16, [x15], #0x40
      7c: f1004231     	subs	x17, x17, #0x10
      80: 54fffea1     	b.ne	0x54 <ltmp0+0x54>
      84: 9100058c     	add	x12, x12, #0x1
      88: 8b0b01ce     	add	x14, x14, x11
      8c: f118019f     	cmp	x12, #0x600
      90: 54fffda1     	b.ne	0x44 <ltmp0+0x44>
      94: 91000508     	add	x8, x8, #0x1
      98: 8b0b014a     	add	x10, x10, x11
      9c: f118011f     	cmp	x8, #0x600
      a0: 54fffcc1     	b.ne	0x38 <ltmp0+0x38>
      a4: a9427bfd     	ldp	x29, x30, [sp, #0x20]
      a8: a9414ff4     	ldp	x20, x19, [sp, #0x10]
      ac: a8c357f6     	ldp	x22, x21, [sp], #0x30
      b0: d65f03c0     	ret

00000000000000b4 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm>:
      b4: a9bc5ff8     	stp	x24, x23, [sp, #-0x40]!
      b8: a90157f6     	stp	x22, x21, [sp, #0x10]
      bc: a9024ff4     	stp	x20, x19, [sp, #0x20]
      c0: a9037bfd     	stp	x29, x30, [sp, #0x30]
      c4: 9100c3fd     	add	x29, sp, #0x30
      c8: aa0503f3     	mov	x19, x5
      cc: aa0403f4     	mov	x20, x4
      d0: aa0303f5     	mov	x21, x3
      d4: aa0203f6     	mov	x22, x2
      d8: aa0103f8     	mov	x24, x1
      dc: aa0003f7     	mov	x23, x0
      e0: 9b057c68     	mul	x8, x3, x5
      e4: d37ef501     	lsl	x1, x8, #2
      e8: aa0203e0     	mov	x0, x2
      ec: 94000000     	bl	0xec <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x38>
      f0: b4000e15     	cbz	x21, 0x2b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1fc>
      f4: b4000df4     	cbz	x20, 0x2b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1fc>
      f8: b4000dd3     	cbz	x19, 0x2b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1fc>
      fc: f100127f     	cmp	x19, #0x4
     100: 540004a2     	b.hs	0x194 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xe0>
     104: d2800008     	mov	x8, #0x0                ; =0
     108: 91002309     	add	x9, x24, #0x8
     10c: d37ef66a     	lsl	x10, x19, #2
     110: d37ef68b     	lsl	x11, x20, #2
     114: 14000006     	b	0x12c <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x78>
     118: bd000180     	str	s0, [x12]
     11c: 91000508     	add	x8, x8, #0x1
     120: 8b0b02f7     	add	x23, x23, x11
     124: eb15011f     	cmp	x8, x21
     128: 54000c40     	b.eq	0x2b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1fc>
     12c: 9b137d0c     	mul	x12, x8, x19
     130: 8b0c0acc     	add	x12, x22, x12, lsl #2
     134: bd400180     	ldr	s0, [x12]
     138: aa1703ed     	mov	x13, x23
     13c: aa0903ee     	mov	x14, x9
     140: aa1403ef     	mov	x15, x20
     144: 14000006     	b	0x15c <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xa8>
     148: bc5f81c2     	ldur	s2, [x14, #-0x8]
     14c: 1f020020     	fmadd	s0, s1, s2, s0
     150: 8b0a01ce     	add	x14, x14, x10
     154: f10005ef     	subs	x15, x15, #0x1
     158: 54fffe00     	b.eq	0x118 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x64>
     15c: bc4045a1     	ldr	s1, [x13], #0x4
     160: f100067f     	cmp	x19, #0x1
     164: 54ffff20     	b.eq	0x148 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x94>
     168: bc5fc1c2     	ldur	s2, [x14, #-0x4]
     16c: bd400583     	ldr	s3, [x12, #0x4]
     170: 1f020c22     	fmadd	s2, s1, s2, s3
     174: bd000582     	str	s2, [x12, #0x4]
     178: f1000a7f     	cmp	x19, #0x2
     17c: 54fffe60     	b.eq	0x148 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x94>
     180: bd4001c2     	ldr	s2, [x14]
     184: bd400983     	ldr	s3, [x12, #0x8]
     188: 1f020c22     	fmadd	s2, s1, s2, s3
     18c: bd000982     	str	s2, [x12, #0x8]
     190: 17ffffee     	b	0x148 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x94>
     194: d2800008     	mov	x8, #0x0                ; =0
     198: 927cee69     	and	x9, x19, #0xfffffffffffffff0
     19c: 927e066a     	and	x10, x19, #0xc
     1a0: 927ef66b     	and	x11, x19, #0xfffffffffffffffc
     1a4: 9100830c     	add	x12, x24, #0x20
     1a8: d37ef66d     	lsl	x13, x19, #2
     1ac: 910082ce     	add	x14, x22, #0x20
     1b0: cb0b03ef     	neg	x15, x11
     1b4: 14000006     	b	0x1cc <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x118>
     1b8: 91000508     	add	x8, x8, #0x1
     1bc: 8b0d01ce     	add	x14, x14, x13
     1c0: 8b0d02d6     	add	x22, x22, x13
     1c4: eb15011f     	cmp	x8, x21
     1c8: 54000740     	b.eq	0x2b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1fc>
     1cc: d2800010     	mov	x16, #0x0               ; =0
     1d0: 9b147d11     	mul	x17, x8, x20
     1d4: 8b110af1     	add	x17, x23, x17, lsl #2
     1d8: aa1803e0     	mov	x0, x24
     1dc: aa0c03e1     	mov	x1, x12
     1e0: 14000006     	b	0x1f8 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x144>
     1e4: 91000610     	add	x16, x16, #0x1
     1e8: 8b0d0021     	add	x1, x1, x13
     1ec: 8b0d0000     	add	x0, x0, x13
     1f0: eb14021f     	cmp	x16, x20
     1f4: 54fffe20     	b.eq	0x1b8 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x104>
     1f8: bc707a20     	ldr	s0, [x17, x16, lsl #2]
     1fc: f100427f     	cmp	x19, #0x10
     200: 54000062     	b.hs	0x20c <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x158>
     204: d2800003     	mov	x3, #0x0                ; =0
     208: 14000015     	b	0x25c <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1a8>
     20c: aa0e03e2     	mov	x2, x14
     210: aa0103e3     	mov	x3, x1
     214: aa0903e4     	mov	x4, x9
     218: ad7f0861     	ldp	q1, q2, [x3, #-0x20]
     21c: acc21063     	ldp	q3, q4, [x3], #0x40
     220: ad7f1845     	ldp	q5, q6, [x2, #-0x20]
     224: ad404047     	ldp	q7, q16, [x2]
     228: 4f801025     	fmla.4s	v5, v1, v0[0]
     22c: 4f801046     	fmla.4s	v6, v2, v0[0]
     230: 4f801067     	fmla.4s	v7, v3, v0[0]
     234: 4f801090     	fmla.4s	v16, v4, v0[0]
     238: ad3f1845     	stp	q5, q6, [x2, #-0x20]
     23c: ac824047     	stp	q7, q16, [x2], #0x40
     240: f1004084     	subs	x4, x4, #0x10
     244: 54fffea1     	b.ne	0x218 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x164>
     248: eb09027f     	cmp	x19, x9
     24c: 54fffcc0     	b.eq	0x1e4 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x130>
     250: aa0903e3     	mov	x3, x9
     254: aa0903e2     	mov	x2, x9
     258: b40001ca     	cbz	x10, 0x290 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1dc>
     25c: 8b0301e2     	add	x2, x15, x3
     260: d37ef464     	lsl	x4, x3, #2
     264: 8b0402c3     	add	x3, x22, x4
     268: 8b040004     	add	x4, x0, x4
     26c: 3cc10481     	ldr	q1, [x4], #0x10
     270: 3dc00062     	ldr	q2, [x3]
     274: 4f801022     	fmla.4s	v2, v1, v0[0]
     278: 3c810462     	str	q2, [x3], #0x10
     27c: b1001042     	adds	x2, x2, #0x4
     280: 54ffff61     	b.ne	0x26c <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1b8>
     284: aa0b03e2     	mov	x2, x11
     288: eb0b027f     	cmp	x19, x11
     28c: 54fffac0     	b.eq	0x1e4 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x130>
     290: bc627801     	ldr	s1, [x0, x2, lsl #2]
     294: bc627ac2     	ldr	s2, [x22, x2, lsl #2]
     298: 1f010801     	fmadd	s1, s0, s1, s2
     29c: bc227ac1     	str	s1, [x22, x2, lsl #2]
     2a0: 91000442     	add	x2, x2, #0x1
     2a4: eb02027f     	cmp	x19, x2
     2a8: 54ffff41     	b.ne	0x290 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1dc>
     2ac: 17ffffce     	b	0x1e4 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x130>
     2b0: a9437bfd     	ldp	x29, x30, [sp, #0x30]
     2b4: a9424ff4     	ldp	x20, x19, [sp, #0x20]
     2b8: a94157f6     	ldp	x22, x21, [sp, #0x10]
     2bc: a8c45ff8     	ldp	x24, x23, [sp], #0x40
     2c0: d65f03c0     	ret
