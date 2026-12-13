000000010000193c <__ZL14traverse_chainPKmm>:
10000193c: d2800008    	mov	x8, #0x0                ; =0
100001940: b4000081    	cbz	x1, 0x100001950 <__ZL14traverse_chainPKmm+0x14>
100001944: f8687808    	ldr	x8, [x0, x8, lsl #3]
100001948: f1000421    	subs	x1, x1, #0x1
10000194c: 54ffffc1    	b.ne	0x100001944 <__ZL14traverse_chainPKmm+0x8>
100001950: aa0803e0    	mov	x0, x8
100001954: d65f03c0    	ret
