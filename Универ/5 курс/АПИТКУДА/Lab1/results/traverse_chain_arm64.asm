000000010000645c <__ZN4lab112_GLOBAL__N_114traverse_chainEPKmm>:
10000645c: d2800008    	mov	x8, #0x0                ; =0
100006460: b4000081    	cbz	x1, 0x100006470 <__ZN4lab112_GLOBAL__N_114traverse_chainEPKmm+0x14>
100006464: f8687808    	ldr	x8, [x0, x8, lsl #3]
100006468: f1000421    	subs	x1, x1, #0x1
10000646c: 54ffffc1    	b.ne	0x100006464 <__ZN4lab112_GLOBAL__N_114traverse_chainEPKmm+0x8>
100006470: aa0803e0    	mov	x0, x8
100006474: d65f03c0    	ret
