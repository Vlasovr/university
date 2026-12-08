
build/matmul_scalar.o:	file format mach-o arm64

Disassembly of section __TEXT,__text:

0000000000000000 <ltmp0>:
       0: a9bd57f6     	stp	x22, x21, [sp, #-0x30]!
       4: a9014ff4     	stp	x20, x19, [sp, #0x10]
       8: a9027bfd     	stp	x29, x30, [sp, #0x20]
       c: 910083fd     	add	x29, sp, #0x20
      10: aa0203f3     	mov	x19, x2
      14: aa0103f4     	mov	x20, x1
      18: aa0003f5     	mov	x21, x0
      1c: aa0203e0     	mov	x0, x2
      20: 52a01201     	mov	w1, #0x900000           ; =9437184
      24: 94000000     	bl	0x24 <ltmp0+0x24>
      28: d2800008     	mov	x8, #0x0                ; =0
      2c: 52830009     	mov	w9, #0x1800             ; =6144
      30: d280000a     	mov	x10, #0x0               ; =0
      34: 9b09550b     	madd	x11, x8, x9, x21
      38: aa1403ec     	mov	x12, x20
      3c: d280000d     	mov	x13, #0x0               ; =0
      40: bc6a7960     	ldr	s0, [x11, x10, lsl #2]
      44: bc6d7981     	ldr	s1, [x12, x13, lsl #2]
      48: bc6d7a62     	ldr	s2, [x19, x13, lsl #2]
      4c: 1f010801     	fmadd	s1, s0, s1, s2
      50: bc2d7a61     	str	s1, [x19, x13, lsl #2]
      54: 910005ad     	add	x13, x13, #0x1
      58: f11801bf     	cmp	x13, #0x600
      5c: 54ffff41     	b.ne	0x44 <ltmp0+0x44>
      60: 9100054a     	add	x10, x10, #0x1
      64: 8b09018c     	add	x12, x12, x9
      68: f118015f     	cmp	x10, #0x600
      6c: 54fffe81     	b.ne	0x3c <ltmp0+0x3c>
      70: 91000508     	add	x8, x8, #0x1
      74: 8b090273     	add	x19, x19, x9
      78: f118011f     	cmp	x8, #0x600
      7c: 54fffda1     	b.ne	0x30 <ltmp0+0x30>
      80: a9427bfd     	ldp	x29, x30, [sp, #0x20]
      84: a9414ff4     	ldp	x20, x19, [sp, #0x10]
      88: a8c357f6     	ldp	x22, x21, [sp], #0x30
      8c: d65f03c0     	ret

0000000000000090 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm>:
      90: a9bc5ff8     	stp	x24, x23, [sp, #-0x40]!
      94: a90157f6     	stp	x22, x21, [sp, #0x10]
      98: a9024ff4     	stp	x20, x19, [sp, #0x20]
      9c: a9037bfd     	stp	x29, x30, [sp, #0x30]
      a0: 9100c3fd     	add	x29, sp, #0x30
      a4: aa0503f3     	mov	x19, x5
      a8: aa0403f4     	mov	x20, x4
      ac: aa0303f5     	mov	x21, x3
      b0: aa0203f6     	mov	x22, x2
      b4: aa0103f7     	mov	x23, x1
      b8: aa0003f8     	mov	x24, x0
      bc: 9b057c68     	mul	x8, x3, x5
      c0: d37ef501     	lsl	x1, x8, #2
      c4: aa0203e0     	mov	x0, x2
      c8: 94000000     	bl	0xc8 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x38>
      cc: b40006b5     	cbz	x21, 0x1a0 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x110>
      d0: b4000694     	cbz	x20, 0x1a0 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x110>
      d4: b4000673     	cbz	x19, 0x1a0 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x110>
      d8: d2800008     	mov	x8, #0x0                ; =0
      dc: 927ffa69     	and	x9, x19, #0xfffffffffffffffe
      e0: cb0903e9     	neg	x9, x9
      e4: 910012ea     	add	x10, x23, #0x4
      e8: d37ef66b     	lsl	x11, x19, #2
      ec: 910012cc     	add	x12, x22, #0x4
      f0: 14000005     	b	0x104 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x74>
      f4: 91000508     	add	x8, x8, #0x1
      f8: 8b0b018c     	add	x12, x12, x11
      fc: eb15011f     	cmp	x8, x21
     100: 54000500     	b.eq	0x1a0 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x110>
     104: d280000d     	mov	x13, #0x0               ; =0
     108: 9b147d0e     	mul	x14, x8, x20
     10c: 8b0e0b0e     	add	x14, x24, x14, lsl #2
     110: 9b137d0f     	mul	x15, x8, x19
     114: 8b0f0acf     	add	x15, x22, x15, lsl #2
     118: aa0a03f0     	mov	x16, x10
     11c: 14000005     	b	0x130 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0xa0>
     120: 910005ad     	add	x13, x13, #0x1
     124: 8b0b0210     	add	x16, x16, x11
     128: eb1401bf     	cmp	x13, x20
     12c: 54fffe40     	b.eq	0xf4 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x64>
     130: bc6d79c0     	ldr	s0, [x14, x13, lsl #2]
     134: f100067f     	cmp	x19, #0x1
     138: 54000081     	b.ne	0x148 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0xb8>
     13c: d2800011     	mov	x17, #0x0               ; =0
     140: 3607ff13     	tbz	w19, #0x0, 0x120 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x90>
     144: 14000010     	b	0x184 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0xf4>
     148: d2800011     	mov	x17, #0x0               ; =0
     14c: aa0c03e0     	mov	x0, x12
     150: aa1003e1     	mov	x1, x16
     154: 2d7f8821     	ldp	s1, s2, [x1, #-0x4]
     158: 2d7f9003     	ldp	s3, s4, [x0, #-0x4]
     15c: 1f010c01     	fmadd	s1, s0, s1, s3
     160: 1f021002     	fmadd	s2, s0, s2, s4
     164: 2d3f8801     	stp	s1, s2, [x0, #-0x4]
     168: d1000a31     	sub	x17, x17, #0x2
     16c: 91002021     	add	x1, x1, #0x8
     170: 91002000     	add	x0, x0, #0x8
     174: eb11013f     	cmp	x9, x17
     178: 54fffee1     	b.ne	0x154 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0xc4>
     17c: cb1103f1     	neg	x17, x17
     180: 3607fd13     	tbz	w19, #0x0, 0x120 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x90>
     184: 9b137da0     	mul	x0, x13, x19
     188: 8b000ae0     	add	x0, x23, x0, lsl #2
     18c: bc717801     	ldr	s1, [x0, x17, lsl #2]
     190: bc7179e2     	ldr	s2, [x15, x17, lsl #2]
     194: 1f010800     	fmadd	s0, s0, s1, s2
     198: bc3179e0     	str	s0, [x15, x17, lsl #2]
     19c: 17ffffe1     	b	0x120 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x90>
     1a0: a9437bfd     	ldp	x29, x30, [sp, #0x30]
     1a4: a9424ff4     	ldp	x20, x19, [sp, #0x20]
     1a8: a94157f6     	ldp	x22, x21, [sp, #0x10]
     1ac: a8c45ff8     	ldp	x24, x23, [sp], #0x40
     1b0: d65f03c0     	ret
