
build/x86_64/scalar_sse2.o:	file format mach-o 64-bit x86-64

Disassembly of section __TEXT,__text:

0000000000000000 <__ZN4lab223matmul_scalar_ikj_fixedEPKfS1_Pf>:
       0: 55                           	pushq	%rbp
       1: 48 89 e5                     	movq	%rsp, %rbp
       4: 41 57                        	pushq	%r15
       6: 41 56                        	pushq	%r14
       8: 53                           	pushq	%rbx
       9: 50                           	pushq	%rax
       a: 48 89 d3                     	movq	%rdx, %rbx
       d: 49 89 f6                     	movq	%rsi, %r14
      10: 49 89 ff                     	movq	%rdi, %r15
      13: be 00 00 90 00               	movl	$0x900000, %esi         ## imm = 0x900000
      18: 48 89 d7                     	movq	%rdx, %rdi
      1b: e8 00 00 00 00               	callq	0x20 <__ZN4lab223matmul_scalar_ikj_fixedEPKfS1_Pf+0x20>
      20: 31 c0                        	xorl	%eax, %eax
      22: 66 66 66 66 66 2e 0f 1f 84 00 00 00 00 00    	nopw	%cs:(%rax,%rax)
      30: 48 8d 0c 40                  	leaq	(%rax,%rax,2), %rcx
      34: 48 c1 e1 0b                  	shlq	$0xb, %rcx
      38: 4c 01 f9                     	addq	%r15, %rcx
      3b: 4c 89 f2                     	movq	%r14, %rdx
      3e: 31 f6                        	xorl	%esi, %esi
      40: f3 0f 10 04 b1               	movss	(%rcx,%rsi,4), %xmm0
      45: bf 02 00 00 00               	movl	$0x2, %edi
      4a: 66 0f 1f 44 00 00            	nopw	(%rax,%rax)
      50: f3 0f 10 4c ba f8            	movss	-0x8(%rdx,%rdi,4), %xmm1
      56: f3 0f 59 c8                  	mulss	%xmm0, %xmm1
      5a: f3 0f 58 4c bb f8            	addss	-0x8(%rbx,%rdi,4), %xmm1
      60: f3 0f 11 4c bb f8            	movss	%xmm1, -0x8(%rbx,%rdi,4)
      66: f3 0f 10 4c ba fc            	movss	-0x4(%rdx,%rdi,4), %xmm1
      6c: f3 0f 59 c8                  	mulss	%xmm0, %xmm1
      70: f3 0f 58 4c bb fc            	addss	-0x4(%rbx,%rdi,4), %xmm1
      76: f3 0f 11 4c bb fc            	movss	%xmm1, -0x4(%rbx,%rdi,4)
      7c: f3 0f 10 0c ba               	movss	(%rdx,%rdi,4), %xmm1
      81: f3 0f 59 c8                  	mulss	%xmm0, %xmm1
      85: f3 0f 58 0c bb               	addss	(%rbx,%rdi,4), %xmm1
      8a: f3 0f 11 0c bb               	movss	%xmm1, (%rbx,%rdi,4)
      8f: 48 83 c7 03                  	addq	$0x3, %rdi
      93: 48 81 ff 02 06 00 00         	cmpq	$0x602, %rdi            ## imm = 0x602
      9a: 75 b4                        	jne	0x50 <__ZN4lab223matmul_scalar_ikj_fixedEPKfS1_Pf+0x50>
      9c: 48 ff c6                     	incq	%rsi
      9f: 48 81 c2 00 18 00 00         	addq	$0x1800, %rdx           ## imm = 0x1800
      a6: 48 81 fe 00 06 00 00         	cmpq	$0x600, %rsi            ## imm = 0x600
      ad: 75 91                        	jne	0x40 <__ZN4lab223matmul_scalar_ikj_fixedEPKfS1_Pf+0x40>
      af: 48 ff c0                     	incq	%rax
      b2: 48 81 c3 00 18 00 00         	addq	$0x1800, %rbx           ## imm = 0x1800
      b9: 48 3d 00 06 00 00            	cmpq	$0x600, %rax            ## imm = 0x600
      bf: 0f 85 6b ff ff ff            	jne	0x30 <__ZN4lab223matmul_scalar_ikj_fixedEPKfS1_Pf+0x30>
      c5: 48 83 c4 08                  	addq	$0x8, %rsp
      c9: 5b                           	popq	%rbx
      ca: 41 5e                        	popq	%r14
      cc: 41 5f                        	popq	%r15
      ce: 5d                           	popq	%rbp
      cf: c3                           	retq

00000000000000d0 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm>:
      d0: 55                           	pushq	%rbp
      d1: 48 89 e5                     	movq	%rsp, %rbp
      d4: 41 57                        	pushq	%r15
      d6: 41 56                        	pushq	%r14
      d8: 41 55                        	pushq	%r13
      da: 41 54                        	pushq	%r12
      dc: 53                           	pushq	%rbx
      dd: 48 83 ec 18                  	subq	$0x18, %rsp
      e1: 4c 89 cb                     	movq	%r9, %rbx
      e4: 4d 89 c6                     	movq	%r8, %r14
      e7: 49 89 cf                     	movq	%rcx, %r15
      ea: 49 89 f5                     	movq	%rsi, %r13
      ed: 48 89 7d c8                  	movq	%rdi, -0x38(%rbp)
      f1: 48 89 ce                     	movq	%rcx, %rsi
      f4: 49 0f af f1                  	imulq	%r9, %rsi
      f8: 48 c1 e6 02                  	shlq	$0x2, %rsi
      fc: 48 89 55 d0                  	movq	%rdx, -0x30(%rbp)
     100: 48 89 d7                     	movq	%rdx, %rdi
     103: e8 00 00 00 00               	callq	0x108 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x38>
     108: 4c 89 7d c0                  	movq	%r15, -0x40(%rbp)
     10c: 4d 85 ff                     	testq	%r15, %r15
     10f: 0f 94 c0                     	sete	%al
     112: 4d 85 f6                     	testq	%r14, %r14
     115: 0f 94 c1                     	sete	%cl
     118: 08 c1                        	orb	%al, %cl
     11a: 48 85 db                     	testq	%rbx, %rbx
     11d: 0f 94 c0                     	sete	%al
     120: 08 c8                        	orb	%cl, %al
     122: 74 0f                        	je	0x133 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x63>
     124: 48 83 c4 18                  	addq	$0x18, %rsp
     128: 5b                           	popq	%rbx
     129: 41 5c                        	popq	%r12
     12b: 41 5d                        	popq	%r13
     12d: 41 5e                        	popq	%r14
     12f: 41 5f                        	popq	%r15
     131: 5d                           	popq	%rbp
     132: c3                           	retq
     133: 48 89 d8                     	movq	%rbx, %rax
     136: 48 83 e0 fe                  	andq	$-0x2, %rax
     13a: 49 8d 4d 04                  	leaq	0x4(%r13), %rcx
     13e: 48 8d 14 9d 00 00 00 00      	leaq	(,%rbx,4), %rdx
     146: 48 8b 75 d0                  	movq	-0x30(%rbp), %rsi
     14a: 48 83 c6 04                  	addq	$0x4, %rsi
     14e: 31 ff                        	xorl	%edi, %edi
     150: eb 1a                        	jmp	0x16c <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x9c>
     152: 66 66 66 66 66 2e 0f 1f 84 00 00 00 00 00    	nopw	%cs:(%rax,%rax)
     160: 48 ff c7                     	incq	%rdi
     163: 48 01 d6                     	addq	%rdx, %rsi
     166: 48 3b 7d c0                  	cmpq	-0x40(%rbp), %rdi
     16a: 74 b8                        	je	0x124 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x54>
     16c: 49 89 f8                     	movq	%rdi, %r8
     16f: 4d 0f af c6                  	imulq	%r14, %r8
     173: 4c 8b 4d c8                  	movq	-0x38(%rbp), %r9
     177: 4f 8d 04 81                  	leaq	(%r9,%r8,4), %r8
     17b: 49 89 f9                     	movq	%rdi, %r9
     17e: 4c 0f af cb                  	imulq	%rbx, %r9
     182: 4c 8b 55 d0                  	movq	-0x30(%rbp), %r10
     186: 4f 8d 0c 8a                  	leaq	(%r10,%r9,4), %r9
     18a: 49 89 ca                     	movq	%rcx, %r10
     18d: 45 31 ff                     	xorl	%r15d, %r15d
     190: eb 19                        	jmp	0x1ab <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0xdb>
     192: 66 66 66 66 66 2e 0f 1f 84 00 00 00 00 00    	nopw	%cs:(%rax,%rax)
     1a0: 49 ff c7                     	incq	%r15
     1a3: 49 01 d2                     	addq	%rdx, %r10
     1a6: 4d 39 f7                     	cmpq	%r14, %r15
     1a9: 74 b5                        	je	0x160 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x90>
     1ab: f3 43 0f 10 04 b8            	movss	(%r8,%r15,4), %xmm0
     1b1: 45 31 e4                     	xorl	%r12d, %r12d
     1b4: 48 83 fb 01                  	cmpq	$0x1, %rbx
     1b8: 74 3e                        	je	0x1f8 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0x128>
     1ba: 66 0f 1f 44 00 00            	nopw	(%rax,%rax)
     1c0: f3 43 0f 10 4c a2 fc         	movss	-0x4(%r10,%r12,4), %xmm1
     1c7: f3 0f 59 c8                  	mulss	%xmm0, %xmm1
     1cb: f3 42 0f 58 4c a6 fc         	addss	-0x4(%rsi,%r12,4), %xmm1
     1d2: f3 42 0f 11 4c a6 fc         	movss	%xmm1, -0x4(%rsi,%r12,4)
     1d9: f3 43 0f 10 0c a2            	movss	(%r10,%r12,4), %xmm1
     1df: f3 0f 59 c8                  	mulss	%xmm0, %xmm1
     1e3: f3 42 0f 58 0c a6            	addss	(%rsi,%r12,4), %xmm1
     1e9: f3 42 0f 11 0c a6            	movss	%xmm1, (%rsi,%r12,4)
     1ef: 49 83 c4 02                  	addq	$0x2, %r12
     1f3: 4c 39 e0                     	cmpq	%r12, %rax
     1f6: 75 c8                        	jne	0x1c0 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0xf0>
     1f8: f6 c3 01                     	testb	$0x1, %bl
     1fb: 74 a3                        	je	0x1a0 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0xd0>
     1fd: 4d 89 fb                     	movq	%r15, %r11
     200: 4c 0f af db                  	imulq	%rbx, %r11
     204: 4e 8d 1c 9d 00 00 00 00      	leaq	(,%r11,4), %r11
     20c: 4d 01 eb                     	addq	%r13, %r11
     20f: f3 43 0f 59 04 a3            	mulss	(%r11,%r12,4), %xmm0
     215: f3 43 0f 58 04 a1            	addss	(%r9,%r12,4), %xmm0
     21b: f3 43 0f 11 04 a1            	movss	%xmm0, (%r9,%r12,4)
     221: e9 7a ff ff ff               	jmp	0x1a0 <__ZN4lab221matmul_scalar_ikj_dynEPKfS1_Pfmmm+0xd0>
