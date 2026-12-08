
build/matmul_simd.o:	file format mach-o arm64

Disassembly of section __TEXT,__text:

0000000000000000 <ltmp0>:
       0: 5280c003     	mov	w3, #0x600              ; =1536
       4: 5280c004     	mov	w4, #0x600              ; =1536
       8: 5280c005     	mov	w5, #0x600              ; =1536
       c: 14000000     	b	0xc <ltmp0+0xc>

0000000000000010 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm>:
      10: d10383ff     	sub	sp, sp, #0xe0
      14: a9086ffc     	stp	x28, x27, [sp, #0x80]
      18: a90967fa     	stp	x26, x25, [sp, #0x90]
      1c: a90a5ff8     	stp	x24, x23, [sp, #0xa0]
      20: a90b57f6     	stp	x22, x21, [sp, #0xb0]
      24: a90c4ff4     	stp	x20, x19, [sp, #0xc0]
      28: a90d7bfd     	stp	x29, x30, [sp, #0xd0]
      2c: 910343fd     	add	x29, sp, #0xd0
      30: aa0503f3     	mov	x19, x5
      34: aa0403f4     	mov	x20, x4
      38: aa0303f5     	mov	x21, x3
      3c: aa0103f8     	mov	x24, x1
      40: f9002fe0     	str	x0, [sp, #0x58]
      44: 9b057c68     	mul	x8, x3, x5
      48: d37ef501     	lsl	x1, x8, #2
      4c: f90023e2     	str	x2, [sp, #0x40]
      50: aa0203e0     	mov	x0, x2
      54: 94000000     	bl	0x54 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x44>
      58: f9002bf5     	str	x21, [sp, #0x50]
      5c: b4003095     	cbz	x21, 0x66c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x65c>
      60: d280001e     	mov	x30, #0x0               ; =0
      64: d1001269     	sub	x9, x19, #0x4
      68: 9240066e     	and	x14, x19, #0x3
      6c: d37cee6b     	lsl	x11, x19, #4
      70: f94023e8     	ldr	x8, [sp, #0x40]
      74: 9100810c     	add	x12, x8, #0x20
      78: d37ef66d     	lsl	x13, x19, #2
      7c: 8b0d030f     	add	x15, x24, x13
      80: 8b130f0a     	add	x10, x24, x19, lsl #3
      84: a9033fea     	stp	x10, x15, [sp, #0x30]
      88: 5280018a     	mov	w10, #0xc               ; =12
      8c: 9b0a626a     	madd	x10, x19, x10, x24
      90: f90017ea     	str	x10, [sp, #0x28]
      94: 9100814a     	add	x10, x10, #0x20
      98: f90013ea     	str	x10, [sp, #0x20]
      9c: 910081ea     	add	x10, x15, #0x20
      a0: f9000fea     	str	x10, [sp, #0x18]
      a4: 9100c30a     	add	x10, x24, #0x30
      a8: f9000bea     	str	x10, [sp, #0x10]
      ac: 9100c102     	add	x2, x8, #0x30
      b0: cb1301ca     	sub	x10, x14, x19
      b4: 9100114a     	add	x10, x10, #0x4
      b8: a93a2bae     	stp	x14, x10, [x29, #-0x60]
      bc: 9100230a     	add	x10, x24, #0x8
      c0: f90007ea     	str	x10, [sp, #0x8]
      c4: d37ef68a     	lsl	x10, x20, #2
      c8: f90027ea     	str	x10, [sp, #0x48]
      cc: f9402fea     	ldr	x10, [sp, #0x58]
      d0: f90037ea     	str	x10, [sp, #0x68]
      d4: aa0803ea     	mov	x10, x8
      d8: 1400000d     	b	0x10c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xfc>
      dc: bd0001c0     	str	s0, [x14]
      e0: 910007de     	add	x30, x30, #0x1
      e4: 8b0d018c     	add	x12, x12, x13
      e8: 8b0d014a     	add	x10, x10, x13
      ec: 8b0d0042     	add	x2, x2, x13
      f0: f94027e8     	ldr	x8, [sp, #0x48]
      f4: f94037ee     	ldr	x14, [sp, #0x68]
      f8: 8b0801ce     	add	x14, x14, x8
      fc: f90037ee     	str	x14, [sp, #0x68]
     100: f9402be8     	ldr	x8, [sp, #0x50]
     104: eb0803df     	cmp	x30, x8
     108: 54002b20     	b.eq	0x66c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x65c>
     10c: f90033fe     	str	x30, [sp, #0x60]
     110: 9b147fce     	mul	x14, x30, x20
     114: f9402fe8     	ldr	x8, [sp, #0x58]
     118: 8b0e0919     	add	x25, x8, x14, lsl #2
     11c: f100129f     	cmp	x20, #0x4
     120: 54000482     	b.hs	0x1b0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x1a0>
     124: d280001a     	mov	x26, #0x0               ; =0
     128: eb1a028f     	subs	x15, x20, x26
     12c: f94033fe     	ldr	x30, [sp, #0x60]
     130: 54fffd89     	b.ls	0xe0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xd0>
     134: 9b137fce     	mul	x14, x30, x19
     138: f94023e8     	ldr	x8, [sp, #0x40]
     13c: 8b0e090e     	add	x14, x8, x14, lsl #2
     140: f100127f     	cmp	x19, #0x4
     144: 54001da2     	b.hs	0x4f8 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x4e8>
     148: b4fffcd3     	cbz	x19, 0xe0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xd0>
     14c: bd4001c0     	ldr	s0, [x14]
     150: f94007e8     	ldr	x8, [sp, #0x8]
     154: 9b1a21b0     	madd	x16, x13, x26, x8
     158: f94037e8     	ldr	x8, [sp, #0x68]
     15c: 8b1a0911     	add	x17, x8, x26, lsl #2
     160: 14000006     	b	0x178 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x168>
     164: bc5f8202     	ldur	s2, [x16, #-0x8]
     168: 1f020020     	fmadd	s0, s1, s2, s0
     16c: 8b0d0210     	add	x16, x16, x13
     170: f10005ef     	subs	x15, x15, #0x1
     174: 54fffb40     	b.eq	0xdc <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xcc>
     178: bc404621     	ldr	s1, [x17], #0x4
     17c: f100067f     	cmp	x19, #0x1
     180: 54ffff20     	b.eq	0x164 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x154>
     184: bc5fc202     	ldur	s2, [x16, #-0x4]
     188: bd4005c3     	ldr	s3, [x14, #0x4]
     18c: 1f020c22     	fmadd	s2, s1, s2, s3
     190: bd0005c2     	str	s2, [x14, #0x4]
     194: f1000a7f     	cmp	x19, #0x2
     198: 54fffe60     	b.eq	0x164 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x154>
     19c: bd400202     	ldr	s2, [x16]
     1a0: bd4009c3     	ldr	s3, [x14, #0x8]
     1a4: 1f020c22     	fmadd	s2, s1, s2, s3
     1a8: bd0009c2     	str	s2, [x14, #0x8]
     1ac: 17ffffee     	b	0x164 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x154>
     1b0: d280001a     	mov	x26, #0x0               ; =0
     1b4: a941d7f0     	ldp	x16, x21, [sp, #0x18]
     1b8: a94297fe     	ldp	x30, x5, [sp, #0x28]
     1bc: f9401fee     	ldr	x14, [sp, #0x38]
     1c0: aa1803f6     	mov	x22, x24
     1c4: 5280008f     	mov	w15, #0x4               ; =4
     1c8: 1400000a     	b	0x1f0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x1e0>
     1cc: 9100134f     	add	x15, x26, #0x4
     1d0: 8b0b02d6     	add	x22, x22, x11
     1d4: 8b0b01ce     	add	x14, x14, x11
     1d8: 8b0b00a5     	add	x5, x5, x11
     1dc: 8b0b03de     	add	x30, x30, x11
     1e0: 8b0b02b5     	add	x21, x21, x11
     1e4: 8b0b0210     	add	x16, x16, x11
     1e8: eb1401ff     	cmp	x15, x20
     1ec: 54fff9e8     	b.hi	0x128 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x118>
     1f0: 8b1a0b31     	add	x17, x25, x26, lsl #2
     1f4: aa0f03fa     	mov	x26, x15
     1f8: 2d400620     	ldp	s0, s1, [x17]
     1fc: 2d410e22     	ldp	s2, s3, [x17, #0x8]
     200: f100427f     	cmp	x19, #0x10
     204: 54000062     	b.hs	0x210 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x200>
     208: d2800001     	mov	x1, #0x0                ; =0
     20c: 14000029     	b	0x2b0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x2a0>
     210: d280000f     	mov	x15, #0x0               ; =0
     214: aa0c03f1     	mov	x17, x12
     218: aa1603e0     	mov	x0, x22
     21c: ad7f1e26     	ldp	q6, q7, [x17, #-0x20]
     220: ad401624     	ldp	q4, q5, [x17]
     224: ad404410     	ldp	q16, q17, [x0]
     228: 4f801206     	fmla.4s	v6, v16, v0[0]
     22c: 4f801227     	fmla.4s	v7, v17, v0[0]
     230: ad414410     	ldp	q16, q17, [x0, #0x20]
     234: 4f801204     	fmla.4s	v4, v16, v0[0]
     238: 4f801225     	fmla.4s	v5, v17, v0[0]
     23c: 8b0d0001     	add	x1, x0, x13
     240: 8b0d0023     	add	x3, x1, x13
     244: ad404430     	ldp	q16, q17, [x1]
     248: 4f811206     	fmla.4s	v6, v16, v1[0]
     24c: 4f811227     	fmla.4s	v7, v17, v1[0]
     250: ad414430     	ldp	q16, q17, [x1, #0x20]
     254: 4f811204     	fmla.4s	v4, v16, v1[0]
     258: 4f811225     	fmla.4s	v5, v17, v1[0]
     25c: ad404470     	ldp	q16, q17, [x3]
     260: 4f821206     	fmla.4s	v6, v16, v2[0]
     264: 4f821227     	fmla.4s	v7, v17, v2[0]
     268: ad414470     	ldp	q16, q17, [x3, #0x20]
     26c: 4f821204     	fmla.4s	v4, v16, v2[0]
     270: 4f821225     	fmla.4s	v5, v17, v2[0]
     274: 8b0d0061     	add	x1, x3, x13
     278: ad404430     	ldp	q16, q17, [x1]
     27c: 4f831206     	fmla.4s	v6, v16, v3[0]
     280: 4f831227     	fmla.4s	v7, v17, v3[0]
     284: ad414430     	ldp	q16, q17, [x1, #0x20]
     288: 4f831204     	fmla.4s	v4, v16, v3[0]
     28c: 4f831225     	fmla.4s	v5, v17, v3[0]
     290: ad3f1e26     	stp	q6, q7, [x17, #-0x20]
     294: 910041e1     	add	x1, x15, #0x10
     298: 910081e3     	add	x3, x15, #0x20
     29c: ac821624     	stp	q4, q5, [x17], #0x40
     2a0: 91010000     	add	x0, x0, #0x40
     2a4: aa0103ef     	mov	x15, x1
     2a8: eb13007f     	cmp	x3, x19
     2ac: 54fffb89     	b.ls	0x21c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x20c>
     2b0: b27e002f     	orr	x15, x1, #0x4
     2b4: eb1301ff     	cmp	x15, x19
     2b8: 54000069     	b.ls	0x2c4 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x2b4>
     2bc: aa0103f1     	mov	x17, x1
     2c0: 1400001b     	b	0x32c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x31c>
     2c4: d37ef42f     	lsl	x15, x1, #2
     2c8: aa1e03e0     	mov	x0, x30
     2cc: aa0503e3     	mov	x3, x5
     2d0: aa0e03e4     	mov	x4, x14
     2d4: aa1603e6     	mov	x6, x22
     2d8: aa0a03e7     	mov	x7, x10
     2dc: 3cef68e4     	ldr	q4, [x7, x15]
     2e0: 3cef68c5     	ldr	q5, [x6, x15]
     2e4: 4f8010a4     	fmla.4s	v4, v5, v0[0]
     2e8: 3cef6885     	ldr	q5, [x4, x15]
     2ec: 4f8110a4     	fmla.4s	v4, v5, v1[0]
     2f0: 3cef6865     	ldr	q5, [x3, x15]
     2f4: 4f8210a4     	fmla.4s	v4, v5, v2[0]
     2f8: 3cef6805     	ldr	q5, [x0, x15]
     2fc: 4f8310a4     	fmla.4s	v4, v5, v3[0]
     300: 3caf68e4     	str	q4, [x7, x15]
     304: 91001031     	add	x17, x1, #0x4
     308: 910040e7     	add	x7, x7, #0x10
     30c: 910040c6     	add	x6, x6, #0x10
     310: 91004084     	add	x4, x4, #0x10
     314: 91004063     	add	x3, x3, #0x10
     318: 91004000     	add	x0, x0, #0x10
     31c: 91002028     	add	x8, x1, #0x8
     320: aa1103e1     	mov	x1, x17
     324: eb13011f     	cmp	x8, x19
     328: 54fffda9     	b.ls	0x2dc <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x2cc>
     32c: eb110264     	subs	x4, x19, x17
     330: 54fff4e9     	b.ls	0x1cc <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x1bc>
     334: f1000c9f     	cmp	x4, #0x3
     338: 54000068     	b.hi	0x344 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x334>
     33c: aa1103ef     	mov	x15, x17
     340: 14000058     	b	0x4a0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x490>
     344: f100409f     	cmp	x4, #0x10
     348: 54000062     	b.hs	0x354 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x344>
     34c: d2800006     	mov	x6, #0x0                ; =0
     350: 14000035     	b	0x424 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x414>
     354: 927cec86     	and	x6, x4, #0xfffffffffffffff0
     358: d37ef621     	lsl	x1, x17, #2
     35c: aa1003fb     	mov	x27, x16
     360: aa0503ef     	mov	x15, x5
     364: aa1603f7     	mov	x23, x22
     368: aa1503fc     	mov	x28, x21
     36c: aa0a03e7     	mov	x7, x10
     370: aa0603e0     	mov	x0, x6
     374: 8b0100e3     	add	x3, x7, x1
     378: ad401464     	ldp	q4, q5, [x3]
     37c: ad411c66     	ldp	q6, q7, [x3, #0x20]
     380: 8b0102e8     	add	x8, x23, x1
     384: ad404510     	ldp	q16, q17, [x8]
     388: ad414d12     	ldp	q18, q19, [x8, #0x20]
     38c: 4f801204     	fmla.4s	v4, v16, v0[0]
     390: 4f801225     	fmla.4s	v5, v17, v0[0]
     394: 4f801246     	fmla.4s	v6, v18, v0[0]
     398: 4f801267     	fmla.4s	v7, v19, v0[0]
     39c: 8b010368     	add	x8, x27, x1
     3a0: ad7f4510     	ldp	q16, q17, [x8, #-0x20]
     3a4: ad404d12     	ldp	q18, q19, [x8]
     3a8: 4f811204     	fmla.4s	v4, v16, v1[0]
     3ac: 4f811225     	fmla.4s	v5, v17, v1[0]
     3b0: 4f811246     	fmla.4s	v6, v18, v1[0]
     3b4: 4f811267     	fmla.4s	v7, v19, v1[0]
     3b8: 8b0101e8     	add	x8, x15, x1
     3bc: ad404510     	ldp	q16, q17, [x8]
     3c0: ad414d12     	ldp	q18, q19, [x8, #0x20]
     3c4: 4f821204     	fmla.4s	v4, v16, v2[0]
     3c8: 4f821225     	fmla.4s	v5, v17, v2[0]
     3cc: 4f821246     	fmla.4s	v6, v18, v2[0]
     3d0: 4f821267     	fmla.4s	v7, v19, v2[0]
     3d4: 8b010388     	add	x8, x28, x1
     3d8: ad7f4510     	ldp	q16, q17, [x8, #-0x20]
     3dc: ad404d12     	ldp	q18, q19, [x8]
     3e0: 4f831204     	fmla.4s	v4, v16, v3[0]
     3e4: 4f831225     	fmla.4s	v5, v17, v3[0]
     3e8: 4f831246     	fmla.4s	v6, v18, v3[0]
     3ec: 4f831267     	fmla.4s	v7, v19, v3[0]
     3f0: ad001464     	stp	q4, q5, [x3]
     3f4: 910100e7     	add	x7, x7, #0x40
     3f8: 9101039c     	add	x28, x28, #0x40
     3fc: ad011c66     	stp	q6, q7, [x3, #0x20]
     400: 910102f7     	add	x23, x23, #0x40
     404: 910101ef     	add	x15, x15, #0x40
     408: 9101037b     	add	x27, x27, #0x40
     40c: f1004000     	subs	x0, x0, #0x10
     410: 54fffb21     	b.ne	0x374 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x364>
     414: eb06009f     	cmp	x4, x6
     418: 54ffeda0     	b.eq	0x1cc <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x1bc>
     41c: f27e049f     	tst	x4, #0xc
     420: 540003e0     	b.eq	0x49c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x48c>
     424: 927ef480     	and	x0, x4, #0xfffffffffffffffc
     428: 8b00022f     	add	x15, x17, x0
     42c: cb0000c1     	sub	x1, x6, x0
     430: 8b060228     	add	x8, x17, x6
     434: d37ef511     	lsl	x17, x8, #2
     438: aa0a03e3     	mov	x3, x10
     43c: aa1603e6     	mov	x6, x22
     440: aa0e03e7     	mov	x7, x14
     444: aa0503f7     	mov	x23, x5
     448: aa1e03fb     	mov	x27, x30
     44c: 3cf16864     	ldr	q4, [x3, x17]
     450: 3cf168c5     	ldr	q5, [x6, x17]
     454: 4f8010a4     	fmla.4s	v4, v5, v0[0]
     458: 3cf168e5     	ldr	q5, [x7, x17]
     45c: 4f8110a4     	fmla.4s	v4, v5, v1[0]
     460: 3cf16ae5     	ldr	q5, [x23, x17]
     464: 4f8210a4     	fmla.4s	v4, v5, v2[0]
     468: 3cf16b65     	ldr	q5, [x27, x17]
     46c: 4f8310a4     	fmla.4s	v4, v5, v3[0]
     470: 3cb16864     	str	q4, [x3, x17]
     474: 9100437b     	add	x27, x27, #0x10
     478: 910042f7     	add	x23, x23, #0x10
     47c: 910040e7     	add	x7, x7, #0x10
     480: 910040c6     	add	x6, x6, #0x10
     484: 91004063     	add	x3, x3, #0x10
     488: b1001021     	adds	x1, x1, #0x4
     48c: 54fffe01     	b.ne	0x44c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x43c>
     490: eb00009f     	cmp	x4, x0
     494: 54ffe9c0     	b.eq	0x1cc <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x1bc>
     498: 14000002     	b	0x4a0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x490>
     49c: 8b06022f     	add	x15, x17, x6
     4a0: d2800011     	mov	x17, #0x0               ; =0
     4a4: cb0f0260     	sub	x0, x19, x15
     4a8: d37ef5e6     	lsl	x6, x15, #2
     4ac: 8b0603cf     	add	x15, x30, x6
     4b0: 8b0600a1     	add	x1, x5, x6
     4b4: 8b0601c3     	add	x3, x14, x6
     4b8: 8b0602c4     	add	x4, x22, x6
     4bc: 8b060146     	add	x6, x10, x6
     4c0: bc7178c4     	ldr	s4, [x6, x17, lsl #2]
     4c4: bc717885     	ldr	s5, [x4, x17, lsl #2]
     4c8: bc717866     	ldr	s6, [x3, x17, lsl #2]
     4cc: 1f051004     	fmadd	s4, s0, s5, s4
     4d0: 1f061024     	fmadd	s4, s1, s6, s4
     4d4: bc717825     	ldr	s5, [x1, x17, lsl #2]
     4d8: bc7179e6     	ldr	s6, [x15, x17, lsl #2]
     4dc: 1f051044     	fmadd	s4, s2, s5, s4
     4e0: 1f061064     	fmadd	s4, s3, s6, s4
     4e4: bc3178c4     	str	s4, [x6, x17, lsl #2]
     4e8: 91000631     	add	x17, x17, #0x1
     4ec: eb11001f     	cmp	x0, x17
     4f0: 54fffe81     	b.ne	0x4c0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x4b0>
     4f4: 17ffff36     	b	0x1cc <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x1bc>
     4f8: 9b1a7db0     	mul	x16, x13, x26
     4fc: f9400be8     	ldr	x8, [sp, #0x10]
     500: 8b10010f     	add	x15, x8, x16
     504: 8b100317     	add	x23, x24, x16
     508: 14000006     	b	0x520 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x510>
     50c: 9100075a     	add	x26, x26, #0x1
     510: 8b0d01ef     	add	x15, x15, x13
     514: 8b0d02f7     	add	x23, x23, x13
     518: eb14035f     	cmp	x26, x20
     51c: 54ffde20     	b.eq	0xe0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xd0>
     520: d2800004     	mov	x4, #0x0                ; =0
     524: d2800011     	mov	x17, #0x0               ; =0
     528: bc7a7b20     	ldr	s0, [x25, x26, lsl #2]
     52c: 9b137f48     	mul	x8, x26, x19
     530: 8b080b03     	add	x3, x24, x8, lsl #2
     534: f85a83a7     	ldur	x7, [x29, #-0x58]
     538: aa0203f5     	mov	x21, x2
     53c: aa0f03f6     	mov	x22, x15
     540: aa0903fb     	mov	x27, x9
     544: 5280009c     	mov	w28, #0x4               ; =4
     548: d37ef628     	lsl	x8, x17, #2
     54c: aa1c03f1     	mov	x17, x28
     550: aa0403e6     	mov	x6, x4
     554: aa1b03e5     	mov	x5, x27
     558: aa1603f0     	mov	x16, x22
     55c: aa1503e1     	mov	x1, x21
     560: aa0703e0     	mov	x0, x7
     564: 3ce869c1     	ldr	q1, [x14, x8]
     568: 3ce86862     	ldr	q2, [x3, x8]
     56c: 4f801041     	fmla.4s	v1, v2, v0[0]
     570: 3ca869c1     	str	q1, [x14, x8]
     574: 9100139c     	add	x28, x28, #0x4
     578: 91000484     	add	x4, x4, #0x1
     57c: d100137b     	sub	x27, x27, #0x4
     580: 910042d6     	add	x22, x22, #0x10
     584: 910042b5     	add	x21, x21, #0x10
     588: 910010e7     	add	x7, x7, #0x4
     58c: eb13039f     	cmp	x28, x19
     590: 54fffdc9     	b.ls	0x548 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x538>
     594: eb13023f     	cmp	x17, x19
     598: 54fffba2     	b.hs	0x50c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x4fc>
     59c: cb060923     	sub	x3, x9, x6, lsl #2
     5a0: f1000c7f     	cmp	x3, #0x3
     5a4: 54000068     	b.hi	0x5b0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x5a0>
     5a8: aa1103f0     	mov	x16, x17
     5ac: 14000026     	b	0x644 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x634>
     5b0: f100407f     	cmp	x3, #0x10
     5b4: 54000062     	b.hs	0x5c0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x5b0>
     5b8: d2800004     	mov	x4, #0x0                ; =0
     5bc: 14000013     	b	0x608 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x5f8>
     5c0: 927cec64     	and	x4, x3, #0xfffffffffffffff0
     5c4: 927ceca5     	and	x5, x5, #0xfffffffffffffff0
     5c8: ad7f0a01     	ldp	q1, q2, [x16, #-0x20]
     5cc: acc21203     	ldp	q3, q4, [x16], #0x40
     5d0: ad7f1825     	ldp	q5, q6, [x1, #-0x20]
     5d4: ad404027     	ldp	q7, q16, [x1]
     5d8: 4f801025     	fmla.4s	v5, v1, v0[0]
     5dc: 4f801046     	fmla.4s	v6, v2, v0[0]
     5e0: 4f801067     	fmla.4s	v7, v3, v0[0]
     5e4: 4f801090     	fmla.4s	v16, v4, v0[0]
     5e8: ad3f1825     	stp	q5, q6, [x1, #-0x20]
     5ec: ac824027     	stp	q7, q16, [x1], #0x40
     5f0: f10040a5     	subs	x5, x5, #0x10
     5f4: 54fffea1     	b.ne	0x5c8 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x5b8>
     5f8: eb04007f     	cmp	x3, x4
     5fc: 54fff880     	b.eq	0x50c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x4fc>
     600: f27e047f     	tst	x3, #0xc
     604: 54000300     	b.eq	0x664 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x654>
     608: f85a03a8     	ldur	x8, [x29, #-0x60]
     60c: cb080068     	sub	x8, x3, x8
     610: 8b080230     	add	x16, x17, x8
     614: 8b000080     	add	x0, x4, x0
     618: 8b110088     	add	x8, x4, x17
     61c: d37ef511     	lsl	x17, x8, #2
     620: 3cf16ae1     	ldr	q1, [x23, x17]
     624: 3cf16942     	ldr	q2, [x10, x17]
     628: 4f801022     	fmla.4s	v2, v1, v0[0]
     62c: 3cb16942     	str	q2, [x10, x17]
     630: 91004231     	add	x17, x17, #0x10
     634: b1001000     	adds	x0, x0, #0x4
     638: 54ffff41     	b.ne	0x620 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x610>
     63c: f85a03a8     	ldur	x8, [x29, #-0x60]
     640: b4fff668     	cbz	x8, 0x50c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x4fc>
     644: bc707ae1     	ldr	s1, [x23, x16, lsl #2]
     648: bc707942     	ldr	s2, [x10, x16, lsl #2]
     64c: 1f010801     	fmadd	s1, s0, s1, s2
     650: bc307941     	str	s1, [x10, x16, lsl #2]
     654: 91000610     	add	x16, x16, #0x1
     658: eb10027f     	cmp	x19, x16
     65c: 54ffff41     	b.ne	0x644 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x634>
     660: 17ffffab     	b	0x50c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x4fc>
     664: 8b040230     	add	x16, x17, x4
     668: 17fffff7     	b	0x644 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x634>
     66c: a94d7bfd     	ldp	x29, x30, [sp, #0xd0]
     670: a94c4ff4     	ldp	x20, x19, [sp, #0xc0]
     674: a94b57f6     	ldp	x22, x21, [sp, #0xb0]
     678: a94a5ff8     	ldp	x24, x23, [sp, #0xa0]
     67c: a94967fa     	ldp	x26, x25, [sp, #0x90]
     680: a9486ffc     	ldp	x28, x27, [sp, #0x80]
     684: 910383ff     	add	sp, sp, #0xe0
     688: d65f03c0     	ret

000000000000068c <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm>:
     68c: 14000000     	b	0x68c <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm>

0000000000000690 <__ZN4lab219active_simd_backendEv>:
     690: 90000000     	adrp	x0, 0x0 <ltmp0>
     694: 91000000     	add	x0, x0, #0x0
     698: d65f03c0     	ret
