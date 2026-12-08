
build/matmul_naive.o:	file format mach-o arm64

Disassembly of section __TEXT,__text:

0000000000000000 <ltmp0>:
       0: d2800008     	mov	x8, #0x0                ; =0
       4: 52830009     	mov	w9, #0x1800             ; =6144
       8: d280000a     	mov	x10, #0x0               ; =0
       c: 9b09090b     	madd	x11, x8, x9, x2
      10: aa0103ec     	mov	x12, x1
      14: d280000d     	mov	x13, #0x0               ; =0
      18: 6f00e400     	movi.2d	v0, #0000000000000000
      1c: aa0003ee     	mov	x14, x0
      20: bc4045c1     	ldr	s1, [x14], #0x4
      24: bc6d6982     	ldr	s2, [x12, x13]
      28: 1f020020     	fmadd	s0, s1, s2, s0
      2c: 8b0901ad     	add	x13, x13, x9
      30: f16401bf     	cmp	x13, #0x900, lsl #12    ; =0x900000
      34: 54ffff61     	b.ne	0x20 <ltmp0+0x20>
      38: bc2a7960     	str	s0, [x11, x10, lsl #2]
      3c: 9100054a     	add	x10, x10, #0x1
      40: 9100118c     	add	x12, x12, #0x4
      44: f118015f     	cmp	x10, #0x600
      48: 54fffe61     	b.ne	0x14 <ltmp0+0x14>
      4c: 91000508     	add	x8, x8, #0x1
      50: 8b090000     	add	x0, x0, x9
      54: f118011f     	cmp	x8, #0x600
      58: 54fffd81     	b.ne	0x8 <ltmp0+0x8>
      5c: d65f03c0     	ret

0000000000000060 <__ZN4lab216matmul_naive_dynEPKfS1_Pfmmm>:
      60: b40003a3     	cbz	x3, 0xd4 <__ZN4lab216matmul_naive_dynEPKfS1_Pfmmm+0x74>
      64: b4000385     	cbz	x5, 0xd4 <__ZN4lab216matmul_naive_dynEPKfS1_Pfmmm+0x74>
      68: b4000384     	cbz	x4, 0xd8 <__ZN4lab216matmul_naive_dynEPKfS1_Pfmmm+0x78>
      6c: d2800008     	mov	x8, #0x0                ; =0
      70: d37ef4a9     	lsl	x9, x5, #2
      74: d37ef48a     	lsl	x10, x4, #2
      78: d280000b     	mov	x11, #0x0               ; =0
      7c: 9b057d0c     	mul	x12, x8, x5
      80: 8b0c084c     	add	x12, x2, x12, lsl #2
      84: aa0103ed     	mov	x13, x1
      88: 6f00e400     	movi.2d	v0, #0000000000000000
      8c: aa0003ee     	mov	x14, x0
      90: aa0d03ef     	mov	x15, x13
      94: aa0403f0     	mov	x16, x4
      98: bc4045c1     	ldr	s1, [x14], #0x4
      9c: bd4001e2     	ldr	s2, [x15]
      a0: 1f020020     	fmadd	s0, s1, s2, s0
      a4: 8b0901ef     	add	x15, x15, x9
      a8: f1000610     	subs	x16, x16, #0x1
      ac: 54ffff61     	b.ne	0x98 <__ZN4lab216matmul_naive_dynEPKfS1_Pfmmm+0x38>
      b0: bc2b7980     	str	s0, [x12, x11, lsl #2]
      b4: 9100056b     	add	x11, x11, #0x1
      b8: 910011ad     	add	x13, x13, #0x4
      bc: eb05017f     	cmp	x11, x5
      c0: 54fffe41     	b.ne	0x88 <__ZN4lab216matmul_naive_dynEPKfS1_Pfmmm+0x28>
      c4: 91000508     	add	x8, x8, #0x1
      c8: 8b0a0000     	add	x0, x0, x10
      cc: eb03011f     	cmp	x8, x3
      d0: 54fffd41     	b.ne	0x78 <__ZN4lab216matmul_naive_dynEPKfS1_Pfmmm+0x18>
      d4: d65f03c0     	ret
      d8: 9b037ca8     	mul	x8, x5, x3
      dc: d37ef501     	lsl	x1, x8, #2
      e0: aa0203e0     	mov	x0, x2
      e4: 14000000     	b	0xe4 <__ZN4lab216matmul_naive_dynEPKfS1_Pfmmm+0x84>
