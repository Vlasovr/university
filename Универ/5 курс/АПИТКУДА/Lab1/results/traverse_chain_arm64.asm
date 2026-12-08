00000001000063e0 <__ZN4lab112_GLOBAL__N_114traverse_chainEPKmm>:
1000063e0: d2800008    	mov	x8, #0x0                ; =0
1000063e4: b4000081    	cbz	x1, 0x1000063f4 <__ZN4lab112_GLOBAL__N_114traverse_chainEPKmm+0x14>
1000063e8: f8687808    	ldr	x8, [x0, x8, lsl #3]
1000063ec: f1000421    	subs	x1, x1, #0x1
1000063f0: 54ffffc1    	b.ne	0x1000063e8 <__ZN4lab112_GLOBAL__N_114traverse_chainEPKmm+0x8>
1000063f4: aa0803e0    	mov	x0, x8
1000063f8: d65f03c0    	ret
