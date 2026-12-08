
build/x86_64/autovec_sse2.o:	file format mach-o 64-bit x86-64

Disassembly of section __TEXT,__text:

0000000000000000 <__ZN4lab220matmul_autovec_fixedEPKfS1_Pf>:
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
      1b: e8 00 00 00 00               	callq	0x20 <__ZN4lab220matmul_autovec_fixedEPKfS1_Pf+0x20>
      20: 31 c0                        	xorl	%eax, %eax
      22: 66 66 66 66 66 2e 0f 1f 84 00 00 00 00 00    	nopw	%cs:(%rax,%rax)
      30: 48 8d 0c 40                  	leaq	(%rax,%rax,2), %rcx
      34: 48 c1 e1 0b                  	shlq	$0xb, %rcx
      38: 4c 01 f9                     	addq	%r15, %rcx
      3b: 4c 89 f2                     	movq	%r14, %rdx
      3e: 31 f6                        	xorl	%esi, %esi
      40: f3 0f 10 04 b1               	movss	(%rcx,%rsi,4), %xmm0
      45: 0f c6 c0 00                  	shufps	$0x0, %xmm0, %xmm0      ## xmm0 = xmm0[0,0,0,0]
      49: bf 0c 00 00 00               	movl	$0xc, %edi
      4e: 66 90                        	nop
      50: 0f 10 4c ba d0               	movups	-0x30(%rdx,%rdi,4), %xmm1
      55: 0f 10 54 ba e0               	movups	-0x20(%rdx,%rdi,4), %xmm2
      5a: 0f 59 c8                     	mulps	%xmm0, %xmm1
      5d: 0f 59 d0                     	mulps	%xmm0, %xmm2
      60: 0f 10 5c bb d0               	movups	-0x30(%rbx,%rdi,4), %xmm3
      65: 0f 58 d9                     	addps	%xmm1, %xmm3
      68: 0f 10 4c bb e0               	movups	-0x20(%rbx,%rdi,4), %xmm1
      6d: 0f 58 ca                     	addps	%xmm2, %xmm1
      70: 0f 10 54 bb f0               	movups	-0x10(%rbx,%rdi,4), %xmm2
      75: 0f 10 24 bb                  	movups	(%rbx,%rdi,4), %xmm4
      79: 0f 11 5c bb d0               	movups	%xmm3, -0x30(%rbx,%rdi,4)
      7e: 0f 11 4c bb e0               	movups	%xmm1, -0x20(%rbx,%rdi,4)
      83: 0f 10 4c ba f0               	movups	-0x10(%rdx,%rdi,4), %xmm1
      88: 0f 10 1c ba                  	movups	(%rdx,%rdi,4), %xmm3
      8c: 0f 59 c8                     	mulps	%xmm0, %xmm1
      8f: 0f 58 ca                     	addps	%xmm2, %xmm1
      92: 0f 59 d8                     	mulps	%xmm0, %xmm3
      95: 0f 58 dc                     	addps	%xmm4, %xmm3
      98: 0f 11 4c bb f0               	movups	%xmm1, -0x10(%rbx,%rdi,4)
      9d: 0f 11 1c bb                  	movups	%xmm3, (%rbx,%rdi,4)
      a1: 48 83 c7 10                  	addq	$0x10, %rdi
      a5: 48 81 ff 0c 06 00 00         	cmpq	$0x60c, %rdi            ## imm = 0x60C
      ac: 75 a2                        	jne	0x50 <__ZN4lab220matmul_autovec_fixedEPKfS1_Pf+0x50>
      ae: 48 ff c6                     	incq	%rsi
      b1: 48 81 c2 00 18 00 00         	addq	$0x1800, %rdx           ## imm = 0x1800
      b8: 48 81 fe 00 06 00 00         	cmpq	$0x600, %rsi            ## imm = 0x600
      bf: 0f 85 7b ff ff ff            	jne	0x40 <__ZN4lab220matmul_autovec_fixedEPKfS1_Pf+0x40>
      c5: 48 ff c0                     	incq	%rax
      c8: 48 81 c3 00 18 00 00         	addq	$0x1800, %rbx           ## imm = 0x1800
      cf: 48 3d 00 06 00 00            	cmpq	$0x600, %rax            ## imm = 0x600
      d5: 0f 85 55 ff ff ff            	jne	0x30 <__ZN4lab220matmul_autovec_fixedEPKfS1_Pf+0x30>
      db: 48 83 c4 08                  	addq	$0x8, %rsp
      df: 5b                           	popq	%rbx
      e0: 41 5e                        	popq	%r14
      e2: 41 5f                        	popq	%r15
      e4: 5d                           	popq	%rbp
      e5: c3                           	retq
      e6: 66 2e 0f 1f 84 00 00 00 00 00	nopw	%cs:(%rax,%rax)

00000000000000f0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm>:
      f0: 55                           	pushq	%rbp
      f1: 48 89 e5                     	movq	%rsp, %rbp
      f4: 41 57                        	pushq	%r15
      f6: 41 56                        	pushq	%r14
      f8: 41 55                        	pushq	%r13
      fa: 41 54                        	pushq	%r12
      fc: 53                           	pushq	%rbx
      fd: 48 83 ec 18                  	subq	$0x18, %rsp
     101: 4c 89 cb                     	movq	%r9, %rbx
     104: 4d 89 c6                     	movq	%r8, %r14
     107: 49 89 cf                     	movq	%rcx, %r15
     10a: 49 89 d4                     	movq	%rdx, %r12
     10d: 48 89 75 d0                  	movq	%rsi, -0x30(%rbp)
     111: 49 89 fd                     	movq	%rdi, %r13
     114: 48 89 ce                     	movq	%rcx, %rsi
     117: 49 0f af f1                  	imulq	%r9, %rsi
     11b: 48 c1 e6 02                  	shlq	$0x2, %rsi
     11f: 48 89 d7                     	movq	%rdx, %rdi
     122: e8 00 00 00 00               	callq	0x127 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x37>
     127: 4c 8b 4d d0                  	movq	-0x30(%rbp), %r9
     12b: 4d 85 ff                     	testq	%r15, %r15
     12e: 0f 94 c0                     	sete	%al
     131: 4d 85 f6                     	testq	%r14, %r14
     134: 0f 94 c1                     	sete	%cl
     137: 08 c1                        	orb	%al, %cl
     139: 48 85 db                     	testq	%rbx, %rbx
     13c: 0f 94 c0                     	sete	%al
     13f: 08 c8                        	orb	%cl, %al
     141: 74 0f                        	je	0x152 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x62>
     143: 48 83 c4 18                  	addq	$0x18, %rsp
     147: 5b                           	popq	%rbx
     148: 41 5c                        	popq	%r12
     14a: 41 5d                        	popq	%r13
     14c: 41 5e                        	popq	%r14
     14e: 41 5f                        	popq	%r15
     150: 5d                           	popq	%rbp
     151: c3                           	retq
     152: 4d 89 fa                     	movq	%r15, %r10
     155: 48 83 fb 07                  	cmpq	$0x7, %rbx
     159: 0f 87 26 01 00 00            	ja	0x285 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x195>
     15f: 49 83 c1 18                  	addq	$0x18, %r9
     163: 48 8d 04 9d 00 00 00 00      	leaq	(,%rbx,4), %rax
     16b: 4a 8d 0c b5 00 00 00 00      	leaq	(,%r14,4), %rcx
     173: 31 d2                        	xorl	%edx, %edx
     175: eb 1a                        	jmp	0x191 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xa1>
     177: 66 0f 1f 84 00 00 00 00 00   	nopw	(%rax,%rax)
     180: f3 41 0f 11 04 b4            	movss	%xmm0, (%r12,%rsi,4)
     186: 48 ff c2                     	incq	%rdx
     189: 49 01 cd                     	addq	%rcx, %r13
     18c: 4c 39 d2                     	cmpq	%r10, %rdx
     18f: 74 b2                        	je	0x143 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x53>
     191: 48 89 d6                     	movq	%rdx, %rsi
     194: 48 0f af f3                  	imulq	%rbx, %rsi
     198: f3 41 0f 10 04 b4            	movss	(%r12,%rsi,4), %xmm0
     19e: 4c 89 cf                     	movq	%r9, %rdi
     1a1: 45 31 c0                     	xorl	%r8d, %r8d
     1a4: eb 1e                        	jmp	0x1c4 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xd4>
     1a6: 66 2e 0f 1f 84 00 00 00 00 00	nopw	%cs:(%rax,%rax)
     1b0: f3 0f 59 4f e8               	mulss	-0x18(%rdi), %xmm1
     1b5: f3 0f 58 c1                  	addss	%xmm1, %xmm0
     1b9: 49 ff c0                     	incq	%r8
     1bc: 48 01 c7                     	addq	%rax, %rdi
     1bf: 4d 39 c6                     	cmpq	%r8, %r14
     1c2: 74 bc                        	je	0x180 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x90>
     1c4: f3 43 0f 10 4c 85 00         	movss	(%r13,%r8,4), %xmm1
     1cb: 48 83 fb 01                  	cmpq	$0x1, %rbx
     1cf: 74 df                        	je	0x1b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xc0>
     1d1: f3 0f 10 57 ec               	movss	-0x14(%rdi), %xmm2
     1d6: f3 0f 59 d1                  	mulss	%xmm1, %xmm2
     1da: f3 41 0f 58 54 b4 04         	addss	0x4(%r12,%rsi,4), %xmm2
     1e1: f3 41 0f 11 54 b4 04         	movss	%xmm2, 0x4(%r12,%rsi,4)
     1e8: 48 83 fb 02                  	cmpq	$0x2, %rbx
     1ec: 74 c2                        	je	0x1b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xc0>
     1ee: f3 0f 10 57 f0               	movss	-0x10(%rdi), %xmm2
     1f3: f3 0f 59 d1                  	mulss	%xmm1, %xmm2
     1f7: f3 41 0f 58 54 b4 08         	addss	0x8(%r12,%rsi,4), %xmm2
     1fe: f3 41 0f 11 54 b4 08         	movss	%xmm2, 0x8(%r12,%rsi,4)
     205: 48 83 fb 03                  	cmpq	$0x3, %rbx
     209: 74 a5                        	je	0x1b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xc0>
     20b: f3 0f 10 57 f4               	movss	-0xc(%rdi), %xmm2
     210: f3 0f 59 d1                  	mulss	%xmm1, %xmm2
     214: f3 41 0f 58 54 b4 0c         	addss	0xc(%r12,%rsi,4), %xmm2
     21b: f3 41 0f 11 54 b4 0c         	movss	%xmm2, 0xc(%r12,%rsi,4)
     222: 48 83 fb 04                  	cmpq	$0x4, %rbx
     226: 74 88                        	je	0x1b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xc0>
     228: f3 0f 10 57 f8               	movss	-0x8(%rdi), %xmm2
     22d: f3 0f 59 d1                  	mulss	%xmm1, %xmm2
     231: f3 41 0f 58 54 b4 10         	addss	0x10(%r12,%rsi,4), %xmm2
     238: f3 41 0f 11 54 b4 10         	movss	%xmm2, 0x10(%r12,%rsi,4)
     23f: 48 83 fb 05                  	cmpq	$0x5, %rbx
     243: 0f 84 67 ff ff ff            	je	0x1b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xc0>
     249: f3 0f 10 57 fc               	movss	-0x4(%rdi), %xmm2
     24e: f3 0f 59 d1                  	mulss	%xmm1, %xmm2
     252: f3 41 0f 58 54 b4 14         	addss	0x14(%r12,%rsi,4), %xmm2
     259: f3 41 0f 11 54 b4 14         	movss	%xmm2, 0x14(%r12,%rsi,4)
     260: 48 83 fb 06                  	cmpq	$0x6, %rbx
     264: 0f 84 46 ff ff ff            	je	0x1b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xc0>
     26a: f3 0f 10 17                  	movss	(%rdi), %xmm2
     26e: f3 0f 59 d1                  	mulss	%xmm1, %xmm2
     272: f3 41 0f 58 54 b4 18         	addss	0x18(%r12,%rsi,4), %xmm2
     279: f3 41 0f 11 54 b4 18         	movss	%xmm2, 0x18(%r12,%rsi,4)
     280: e9 2b ff ff ff               	jmp	0x1b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0xc0>
     285: 48 89 d8                     	movq	%rbx, %rax
     288: 48 83 e0 f8                  	andq	$-0x8, %rax
     28c: 48 39 c3                     	cmpq	%rax, %rbx
     28f: 0f 85 9c 00 00 00            	jne	0x331 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x241>
     295: 49 83 c4 10                  	addq	$0x10, %r12
     299: 48 c1 e3 02                  	shlq	$0x2, %rbx
     29d: 49 83 c1 10                  	addq	$0x10, %r9
     2a1: 31 c9                        	xorl	%ecx, %ecx
     2a3: 66 66 66 66 2e 0f 1f 84 00 00 00 00 00       	nopw	%cs:(%rax,%rax)
     2b0: 48 89 ca                     	movq	%rcx, %rdx
     2b3: 49 0f af d6                  	imulq	%r14, %rdx
     2b7: 48 8d 14 95 00 00 00 00      	leaq	(,%rdx,4), %rdx
     2bf: 4c 01 ea                     	addq	%r13, %rdx
     2c2: 4c 89 ce                     	movq	%r9, %rsi
     2c5: 31 ff                        	xorl	%edi, %edi
     2c7: 66 0f 1f 84 00 00 00 00 00   	nopw	(%rax,%rax)
     2d0: f3 0f 10 04 ba               	movss	(%rdx,%rdi,4), %xmm0
     2d5: 0f c6 c0 00                  	shufps	$0x0, %xmm0, %xmm0      ## xmm0 = xmm0[0,0,0,0]
     2d9: 45 31 c0                     	xorl	%r8d, %r8d
     2dc: 0f 1f 40 00                  	nopl	(%rax)
     2e0: 42 0f 10 4c 86 f0            	movups	-0x10(%rsi,%r8,4), %xmm1
     2e6: 42 0f 10 14 86               	movups	(%rsi,%r8,4), %xmm2
     2eb: 43 0f 10 5c 84 f0            	movups	-0x10(%r12,%r8,4), %xmm3
     2f1: 43 0f 10 24 84               	movups	(%r12,%r8,4), %xmm4
     2f6: 0f 59 c8                     	mulps	%xmm0, %xmm1
     2f9: 0f 58 cb                     	addps	%xmm3, %xmm1
     2fc: 0f 59 d0                     	mulps	%xmm0, %xmm2
     2ff: 0f 58 d4                     	addps	%xmm4, %xmm2
     302: 43 0f 11 4c 84 f0            	movups	%xmm1, -0x10(%r12,%r8,4)
     308: 43 0f 11 14 84               	movups	%xmm2, (%r12,%r8,4)
     30d: 49 83 c0 08                  	addq	$0x8, %r8
     311: 4c 39 c0                     	cmpq	%r8, %rax
     314: 75 ca                        	jne	0x2e0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1f0>
     316: 48 ff c7                     	incq	%rdi
     319: 48 01 de                     	addq	%rbx, %rsi
     31c: 4c 39 f7                     	cmpq	%r14, %rdi
     31f: 75 af                        	jne	0x2d0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1e0>
     321: 48 ff c1                     	incq	%rcx
     324: 49 01 dc                     	addq	%rbx, %r12
     327: 4c 39 d1                     	cmpq	%r10, %rcx
     32a: 75 84                        	jne	0x2b0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x1c0>
     32c: e9 12 fe ff ff               	jmp	0x143 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x53>
     331: 49 8d 4c 24 10               	leaq	0x10(%r12), %rcx
     336: 48 8d 14 9d 00 00 00 00      	leaq	(,%rbx,4), %rdx
     33e: 49 8d 71 10                  	leaq	0x10(%r9), %rsi
     342: 48 89 75 c8                  	movq	%rsi, -0x38(%rbp)
     346: 31 ff                        	xorl	%edi, %edi
     348: 4c 89 55 c0                  	movq	%r10, -0x40(%rbp)
     34c: 0f 1f 40 00                  	nopl	(%rax)
     350: 48 89 fe                     	movq	%rdi, %rsi
     353: 49 0f af f6                  	imulq	%r14, %rsi
     357: 4c 8d 04 b5 00 00 00 00      	leaq	(,%rsi,4), %r8
     35f: 4d 01 e8                     	addq	%r13, %r8
     362: 4d 89 cf                     	movq	%r9, %r15
     365: 4c 8b 55 c8                  	movq	-0x38(%rbp), %r10
     369: 45 31 db                     	xorl	%r11d, %r11d
     36c: 0f 1f 40 00                  	nopl	(%rax)
     370: f3 43 0f 10 04 98            	movss	(%r8,%r11,4), %xmm0
     376: 0f 28 c8                     	movaps	%xmm0, %xmm1
     379: 0f c6 c8 00                  	shufps	$0x0, %xmm0, %xmm1      ## xmm1 = xmm1[0,0],xmm0[0,0]
     37d: 31 f6                        	xorl	%esi, %esi
     37f: 90                           	nop
     380: 41 0f 10 54 b2 f0            	movups	-0x10(%r10,%rsi,4), %xmm2
     386: 41 0f 10 1c b2               	movups	(%r10,%rsi,4), %xmm3
     38b: 0f 10 64 b1 f0               	movups	-0x10(%rcx,%rsi,4), %xmm4
     390: 0f 10 2c b1                  	movups	(%rcx,%rsi,4), %xmm5
     394: 0f 59 d1                     	mulps	%xmm1, %xmm2
     397: 0f 58 d4                     	addps	%xmm4, %xmm2
     39a: 0f 59 d9                     	mulps	%xmm1, %xmm3
     39d: 0f 58 dd                     	addps	%xmm5, %xmm3
     3a0: 0f 11 54 b1 f0               	movups	%xmm2, -0x10(%rcx,%rsi,4)
     3a5: 0f 11 1c b1                  	movups	%xmm3, (%rcx,%rsi,4)
     3a9: 48 83 c6 08                  	addq	$0x8, %rsi
     3ad: 48 39 f0                     	cmpq	%rsi, %rax
     3b0: 75 ce                        	jne	0x380 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x290>
     3b2: 48 89 c6                     	movq	%rax, %rsi
     3b5: 66 66 2e 0f 1f 84 00 00 00 00 00     	nopw	%cs:(%rax,%rax)
     3c0: f3 41 0f 10 0c b1            	movss	(%r9,%rsi,4), %xmm1
     3c6: f3 0f 59 c8                  	mulss	%xmm0, %xmm1
     3ca: f3 41 0f 58 0c b4            	addss	(%r12,%rsi,4), %xmm1
     3d0: f3 41 0f 11 0c b4            	movss	%xmm1, (%r12,%rsi,4)
     3d6: 48 ff c6                     	incq	%rsi
     3d9: 48 39 f3                     	cmpq	%rsi, %rbx
     3dc: 75 e2                        	jne	0x3c0 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x2d0>
     3de: 49 ff c3                     	incq	%r11
     3e1: 49 01 d2                     	addq	%rdx, %r10
     3e4: 49 01 d1                     	addq	%rdx, %r9
     3e7: 4d 39 f3                     	cmpq	%r14, %r11
     3ea: 75 84                        	jne	0x370 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x280>
     3ec: 48 ff c7                     	incq	%rdi
     3ef: 48 01 d1                     	addq	%rdx, %rcx
     3f2: 49 01 d4                     	addq	%rdx, %r12
     3f5: 4c 8b 55 c0                  	movq	-0x40(%rbp), %r10
     3f9: 4c 39 d7                     	cmpq	%r10, %rdi
     3fc: 4d 89 f9                     	movq	%r15, %r9
     3ff: 0f 85 4b ff ff ff            	jne	0x350 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x260>
     405: e9 39 fd ff ff               	jmp	0x143 <__ZN4lab218matmul_autovec_dynEPKfS1_Pfmmm+0x53>
