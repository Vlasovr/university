
build/x86_64/simd_sse2.o:	file format mach-o 64-bit x86-64

Disassembly of section __TEXT,__text:

0000000000000000 <__ZN4lab217matmul_simd_fixedEPKfS1_Pf>:
       0: 55                           	pushq	%rbp
       1: 48 89 e5                     	movq	%rsp, %rbp
       4: b9 00 06 00 00               	movl	$0x600, %ecx            ## imm = 0x600
       9: 41 b8 00 06 00 00            	movl	$0x600, %r8d            ## imm = 0x600
       f: 41 b9 00 06 00 00            	movl	$0x600, %r9d            ## imm = 0x600
      15: 5d                           	popq	%rbp
      16: e9 00 00 00 00               	jmp	0x1b <__ZN4lab217matmul_simd_fixedEPKfS1_Pf+0x1b>
      1b: 0f 1f 44 00 00               	nopl	(%rax,%rax)

0000000000000020 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm>:
      20: 55                           	pushq	%rbp
      21: 48 89 e5                     	movq	%rsp, %rbp
      24: 41 57                        	pushq	%r15
      26: 41 56                        	pushq	%r14
      28: 41 55                        	pushq	%r13
      2a: 41 54                        	pushq	%r12
      2c: 53                           	pushq	%rbx
      2d: 48 81 ec a8 00 00 00         	subq	$0xa8, %rsp
      34: 4c 89 cb                     	movq	%r9, %rbx
      37: 4c 89 45 d0                  	movq	%r8, -0x30(%rbp)
      3b: 49 89 ce                     	movq	%rcx, %r14
      3e: 48 89 75 c8                  	movq	%rsi, -0x38(%rbp)
      42: 48 89 7d b8                  	movq	%rdi, -0x48(%rbp)
      46: 48 89 ce                     	movq	%rcx, %rsi
      49: 49 0f af f1                  	imulq	%r9, %rsi
      4d: 48 c1 e6 02                  	shlq	$0x2, %rsi
      51: 48 89 55 c0                  	movq	%rdx, -0x40(%rbp)
      55: 48 89 d7                     	movq	%rdx, %rdi
      58: e8 00 00 00 00               	callq	0x5d <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x3d>
      5d: 4c 89 b5 58 ff ff ff         	movq	%r14, -0xa8(%rbp)
      64: 4d 85 f6                     	testq	%r14, %r14
      67: 0f 84 26 06 00 00            	je	0x693 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x673>
      6d: 4c 8b 65 c0                  	movq	-0x40(%rbp), %r12
      71: 49 8d 44 24 30               	leaq	0x30(%r12), %rax
      76: 48 8d 3c 9d 00 00 00 00      	leaq	(,%rbx,4), %rdi
      7e: 48 89 d9                     	movq	%rbx, %rcx
      81: 48 c1 e1 04                  	shlq	$0x4, %rcx
      85: 48 89 8d 38 ff ff ff         	movq	%rcx, -0xc8(%rbp)
      8c: 48 8b 55 c8                  	movq	-0x38(%rbp), %rdx
      90: 48 8d 0c 9a                  	leaq	(%rdx,%rbx,4), %rcx
      94: 48 89 8d 68 ff ff ff         	movq	%rcx, -0x98(%rbp)
      9b: 48 8d 0c da                  	leaq	(%rdx,%rbx,8), %rcx
      9f: 48 89 8d 70 ff ff ff         	movq	%rcx, -0x90(%rbp)
      a6: 48 8d 0c 5b                  	leaq	(%rbx,%rbx,2), %rcx
      aa: 48 8d 0c 8a                  	leaq	(%rdx,%rcx,4), %rcx
      ae: 48 89 8d 78 ff ff ff         	movq	%rcx, -0x88(%rbp)
      b5: 49 8d 4c 24 10               	leaq	0x10(%r12), %rcx
      ba: 48 89 4d a0                  	movq	%rcx, -0x60(%rbp)
      be: 48 8d 4a 10                  	leaq	0x10(%rdx), %rcx
      c2: 48 89 4d 80                  	movq	%rcx, -0x80(%rbp)
      c6: 48 8d 4b fc                  	leaq	-0x4(%rbx), %rcx
      ca: 48 89 8d 50 ff ff ff         	movq	%rcx, -0xb0(%rbp)
      d1: 48 8d 4a 08                  	leaq	0x8(%rdx), %rcx
      d5: 48 89 4d 88                  	movq	%rcx, -0x78(%rbp)
      d9: 48 8b 4d d0                  	movq	-0x30(%rbp), %rcx
      dd: 48 8d 0c 8d 00 00 00 00      	leaq	(,%rcx,4), %rcx
      e5: 48 89 8d 60 ff ff ff         	movq	%rcx, -0xa0(%rbp)
      ec: 31 c9                        	xorl	%ecx, %ecx
      ee: 48 8b 55 b8                  	movq	-0x48(%rbp), %rdx
      f2: 48 89 7d 98                  	movq	%rdi, -0x68(%rbp)
      f6: eb 31                        	jmp	0x129 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x109>
      f8: f3 0f 11 04 b1               	movss	%xmm0, (%rcx,%rsi,4)
      fd: 0f 1f 00                     	nopl	(%rax)
     100: 48 8b 4d a8                  	movq	-0x58(%rbp), %rcx
     104: 48 ff c1                     	incq	%rcx
     107: 48 01 f8                     	addq	%rdi, %rax
     10a: 49 01 fc                     	addq	%rdi, %r12
     10d: 48 01 7d a0                  	addq	%rdi, -0x60(%rbp)
     111: 48 8b 55 b0                  	movq	-0x50(%rbp), %rdx
     115: 48 03 95 60 ff ff ff         	addq	-0xa0(%rbp), %rdx
     11c: 48 3b 8d 58 ff ff ff         	cmpq	-0xa8(%rbp), %rcx
     123: 0f 84 6a 05 00 00            	je	0x693 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x673>
     129: 48 89 55 b0                  	movq	%rdx, -0x50(%rbp)
     12d: 48 89 4d a8                  	movq	%rcx, -0x58(%rbp)
     131: 48 8b 55 d0                  	movq	-0x30(%rbp), %rdx
     135: 48 0f af ca                  	imulq	%rdx, %rcx
     139: 48 8b 75 b8                  	movq	-0x48(%rbp), %rsi
     13d: 48 8d 0c 8e                  	leaq	(%rsi,%rcx,4), %rcx
     141: 48 89 4d 90                  	movq	%rcx, -0x70(%rbp)
     145: 48 83 fa 04                  	cmpq	$0x4, %rdx
     149: 0f 83 a1 00 00 00            	jae	0x1f0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x1d0>
     14f: 45 31 c9                     	xorl	%r9d, %r9d
     152: 4c 3b 4d d0                  	cmpq	-0x30(%rbp), %r9
     156: 73 a8                        	jae	0x100 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xe0>
     158: 48 83 fb 04                  	cmpq	$0x4, %rbx
     15c: 0f 83 ee 03 00 00            	jae	0x550 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x530>
     162: 48 85 db                     	testq	%rbx, %rbx
     165: 74 99                        	je	0x100 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xe0>
     167: 48 8b 75 a8                  	movq	-0x58(%rbp), %rsi
     16b: 48 0f af f3                  	imulq	%rbx, %rsi
     16f: 48 8b 4d c0                  	movq	-0x40(%rbp), %rcx
     173: f3 0f 10 04 b1               	movss	(%rcx,%rsi,4), %xmm0
     178: 49 89 f8                     	movq	%rdi, %r8
     17b: 4d 0f af c1                  	imulq	%r9, %r8
     17f: 4c 03 45 88                  	addq	-0x78(%rbp), %r8
     183: 48 8b 55 b0                  	movq	-0x50(%rbp), %rdx
     187: eb 21                        	jmp	0x1aa <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x18a>
     189: 0f 1f 80 00 00 00 00         	nopl	(%rax)
     190: f3 41 0f 59 48 f8            	mulss	-0x8(%r8), %xmm1
     196: f3 0f 58 c1                  	addss	%xmm1, %xmm0
     19a: 49 ff c1                     	incq	%r9
     19d: 49 01 f8                     	addq	%rdi, %r8
     1a0: 4c 39 4d d0                  	cmpq	%r9, -0x30(%rbp)
     1a4: 0f 84 4e ff ff ff            	je	0xf8 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xd8>
     1aa: f3 42 0f 10 0c 8a            	movss	(%rdx,%r9,4), %xmm1
     1b0: 48 83 fb 01                  	cmpq	$0x1, %rbx
     1b4: 74 da                        	je	0x190 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x170>
     1b6: f3 41 0f 10 50 fc            	movss	-0x4(%r8), %xmm2
     1bc: f3 0f 59 d1                  	mulss	%xmm1, %xmm2
     1c0: f3 0f 58 54 b1 04            	addss	0x4(%rcx,%rsi,4), %xmm2
     1c6: f3 0f 11 54 b1 04            	movss	%xmm2, 0x4(%rcx,%rsi,4)
     1cc: 48 83 fb 02                  	cmpq	$0x2, %rbx
     1d0: 74 be                        	je	0x190 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x170>
     1d2: f3 41 0f 10 10               	movss	(%r8), %xmm2
     1d7: f3 0f 59 d1                  	mulss	%xmm1, %xmm2
     1db: f3 0f 58 54 b1 08            	addss	0x8(%rcx,%rsi,4), %xmm2
     1e1: f3 0f 11 54 b1 08            	movss	%xmm2, 0x8(%rcx,%rsi,4)
     1e7: eb a7                        	jmp	0x190 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x170>
     1e9: 0f 1f 80 00 00 00 00         	nopl	(%rax)
     1f0: ba 04 00 00 00               	movl	$0x4, %edx
     1f5: 4c 8b 95 78 ff ff ff         	movq	-0x88(%rbp), %r10
     1fc: 4c 8b 9d 70 ff ff ff         	movq	-0x90(%rbp), %r11
     203: 4c 8b bd 68 ff ff ff         	movq	-0x98(%rbp), %r15
     20a: 48 8b 75 c8                  	movq	-0x38(%rbp), %rsi
     20e: 45 31 c9                     	xorl	%r9d, %r9d
     211: eb 39                        	jmp	0x24c <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x22c>
     213: 66 66 66 66 2e 0f 1f 84 00 00 00 00 00       	nopw	%cs:(%rax,%rax)
     220: 4c 8b 8d 30 ff ff ff         	movq	-0xd0(%rbp), %r9
     227: 49 8d 51 04                  	leaq	0x4(%r9), %rdx
     22b: 48 8b 8d 38 ff ff ff         	movq	-0xc8(%rbp), %rcx
     232: 48 01 ce                     	addq	%rcx, %rsi
     235: 49 01 cf                     	addq	%rcx, %r15
     238: 49 01 cb                     	addq	%rcx, %r11
     23b: 49 01 ca                     	addq	%rcx, %r10
     23e: 48 3b 55 d0                  	cmpq	-0x30(%rbp), %rdx
     242: 48 8b 7d 98                  	movq	-0x68(%rbp), %rdi
     246: 0f 87 06 ff ff ff            	ja	0x152 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x132>
     24c: 4c 8b 45 90                  	movq	-0x70(%rbp), %r8
     250: f3 43 0f 10 04 88            	movss	(%r8,%r9,4), %xmm0
     256: f3 43 0f 10 4c 88 04         	movss	0x4(%r8,%r9,4), %xmm1
     25d: f3 43 0f 10 54 88 08         	movss	0x8(%r8,%r9,4), %xmm2
     264: f3 43 0f 10 5c 88 0c         	movss	0xc(%r8,%r9,4), %xmm3
     26b: 48 89 95 30 ff ff ff         	movq	%rdx, -0xd0(%rbp)
     272: 0f 28 e0                     	movaps	%xmm0, %xmm4
     275: 0f c6 e0 00                  	shufps	$0x0, %xmm0, %xmm4      ## xmm4 = xmm4[0,0],xmm0[0,0]
     279: 0f 28 e9                     	movaps	%xmm1, %xmm5
     27c: 0f c6 e9 00                  	shufps	$0x0, %xmm1, %xmm5      ## xmm5 = xmm5[0,0],xmm1[0,0]
     280: 0f 28 f2                     	movaps	%xmm2, %xmm6
     283: 0f c6 f2 00                  	shufps	$0x0, %xmm2, %xmm6      ## xmm6 = xmm6[0,0],xmm2[0,0]
     287: 0f 28 fb                     	movaps	%xmm3, %xmm7
     28a: 0f c6 fb 00                  	shufps	$0x0, %xmm3, %xmm7      ## xmm7 = xmm7[0,0],xmm3[0,0]
     28e: 48 83 fb 10                  	cmpq	$0x10, %rbx
     292: 73 0c                        	jae	0x2a0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x280>
     294: 45 31 ed                     	xorl	%r13d, %r13d
     297: e9 3d 01 00 00               	jmp	0x3d9 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x3b9>
     29c: 0f 1f 40 00                  	nopl	(%rax)
     2a0: 45 31 c9                     	xorl	%r9d, %r9d
     2a3: 66 66 66 66 2e 0f 1f 84 00 00 00 00 00       	nopw	%cs:(%rax,%rax)
     2b0: 46 0f 10 44 88 d0            	movups	-0x30(%rax,%r9,4), %xmm8
     2b6: 46 0f 10 54 88 e0            	movups	-0x20(%rax,%r9,4), %xmm10
     2bc: 46 0f 10 64 88 f0            	movups	-0x10(%rax,%r9,4), %xmm12
     2c2: 46 0f 10 2c 88               	movups	(%rax,%r9,4), %xmm13
     2c7: 4e 8d 34 8e                  	leaq	(%rsi,%r9,4), %r14
     2cb: 46 0f 10 34 8e               	movups	(%rsi,%r9,4), %xmm14
     2d0: 46 0f 10 7c 8e 10            	movups	0x10(%rsi,%r9,4), %xmm15
     2d6: 46 0f 10 5c 8e 20            	movups	0x20(%rsi,%r9,4), %xmm11
     2dc: 46 0f 10 4c 8e 30            	movups	0x30(%rsi,%r9,4), %xmm9
     2e2: 44 0f 59 f4                  	mulps	%xmm4, %xmm14
     2e6: 45 0f 58 f0                  	addps	%xmm8, %xmm14
     2ea: 44 0f 59 fc                  	mulps	%xmm4, %xmm15
     2ee: 45 0f 58 fa                  	addps	%xmm10, %xmm15
     2f2: 44 0f 59 dc                  	mulps	%xmm4, %xmm11
     2f6: 45 0f 58 dc                  	addps	%xmm12, %xmm11
     2fa: 44 0f 59 cc                  	mulps	%xmm4, %xmm9
     2fe: 45 0f 58 cd                  	addps	%xmm13, %xmm9
     302: 45 0f 10 2c 9e               	movups	(%r14,%rbx,4), %xmm13
     307: 45 0f 10 64 9e 10            	movups	0x10(%r14,%rbx,4), %xmm12
     30d: 45 0f 10 54 9e 20            	movups	0x20(%r14,%rbx,4), %xmm10
     313: 45 0f 10 44 9e 30            	movups	0x30(%r14,%rbx,4), %xmm8
     319: 44 0f 59 ed                  	mulps	%xmm5, %xmm13
     31d: 45 0f 58 ee                  	addps	%xmm14, %xmm13
     321: 44 0f 59 e5                  	mulps	%xmm5, %xmm12
     325: 45 0f 58 e7                  	addps	%xmm15, %xmm12
     329: 44 0f 59 d5                  	mulps	%xmm5, %xmm10
     32d: 45 0f 58 d3                  	addps	%xmm11, %xmm10
     331: 44 0f 59 c5                  	mulps	%xmm5, %xmm8
     335: 45 0f 58 c1                  	addps	%xmm9, %xmm8
     339: 48 8d 0c 3f                  	leaq	(%rdi,%rdi), %rcx
     33d: 4c 01 f1                     	addq	%r14, %rcx
     340: 45 0f 10 34 de               	movups	(%r14,%rbx,8), %xmm14
     345: 45 0f 10 7c de 10            	movups	0x10(%r14,%rbx,8), %xmm15
     34b: 45 0f 10 5c de 20            	movups	0x20(%r14,%rbx,8), %xmm11
     351: 45 0f 10 4c de 30            	movups	0x30(%r14,%rbx,8), %xmm9
     357: 44 0f 59 f6                  	mulps	%xmm6, %xmm14
     35b: 45 0f 58 f5                  	addps	%xmm13, %xmm14
     35f: 44 0f 59 fe                  	mulps	%xmm6, %xmm15
     363: 45 0f 58 fc                  	addps	%xmm12, %xmm15
     367: 44 0f 59 de                  	mulps	%xmm6, %xmm11
     36b: 45 0f 58 da                  	addps	%xmm10, %xmm11
     36f: 44 0f 59 ce                  	mulps	%xmm6, %xmm9
     373: 45 0f 58 c8                  	addps	%xmm8, %xmm9
     377: 44 0f 10 04 99               	movups	(%rcx,%rbx,4), %xmm8
     37c: 44 0f 10 54 99 10            	movups	0x10(%rcx,%rbx,4), %xmm10
     382: 44 0f 10 64 99 20            	movups	0x20(%rcx,%rbx,4), %xmm12
     388: 44 0f 10 6c 99 30            	movups	0x30(%rcx,%rbx,4), %xmm13
     38e: 44 0f 59 c7                  	mulps	%xmm7, %xmm8
     392: 45 0f 58 c6                  	addps	%xmm14, %xmm8
     396: 44 0f 59 d7                  	mulps	%xmm7, %xmm10
     39a: 45 0f 58 d7                  	addps	%xmm15, %xmm10
     39e: 44 0f 59 e7                  	mulps	%xmm7, %xmm12
     3a2: 45 0f 58 e3                  	addps	%xmm11, %xmm12
     3a6: 44 0f 59 ef                  	mulps	%xmm7, %xmm13
     3aa: 45 0f 58 e9                  	addps	%xmm9, %xmm13
     3ae: 46 0f 11 44 88 d0            	movups	%xmm8, -0x30(%rax,%r9,4)
     3b4: 46 0f 11 54 88 e0            	movups	%xmm10, -0x20(%rax,%r9,4)
     3ba: 46 0f 11 64 88 f0            	movups	%xmm12, -0x10(%rax,%r9,4)
     3c0: 46 0f 11 2c 88               	movups	%xmm13, (%rax,%r9,4)
     3c5: 4d 8d 69 10                  	leaq	0x10(%r9), %r13
     3c9: 49 83 c1 20                  	addq	$0x20, %r9
     3cd: 49 39 d9                     	cmpq	%rbx, %r9
     3d0: 4d 89 e9                     	movq	%r13, %r9
     3d3: 0f 86 d7 fe ff ff            	jbe	0x2b0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x290>
     3d9: 4c 89 e9                     	movq	%r13, %rcx
     3dc: 48 83 c9 04                  	orq	$0x4, %rcx
     3e0: 48 39 d9                     	cmpq	%rbx, %rcx
     3e3: 77 59                        	ja	0x43e <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x41e>
     3e5: 66 66 2e 0f 1f 84 00 00 00 00 00     	nopw	%cs:(%rax,%rax)
     3f0: 47 0f 10 04 ac               	movups	(%r12,%r13,4), %xmm8
     3f5: 46 0f 10 0c ae               	movups	(%rsi,%r13,4), %xmm9
     3fa: 44 0f 59 cc                  	mulps	%xmm4, %xmm9
     3fe: 45 0f 58 c8                  	addps	%xmm8, %xmm9
     402: 47 0f 10 04 af               	movups	(%r15,%r13,4), %xmm8
     407: 44 0f 59 c5                  	mulps	%xmm5, %xmm8
     40b: 45 0f 58 c1                  	addps	%xmm9, %xmm8
     40f: 47 0f 10 0c ab               	movups	(%r11,%r13,4), %xmm9
     414: 44 0f 59 ce                  	mulps	%xmm6, %xmm9
     418: 45 0f 58 c8                  	addps	%xmm8, %xmm9
     41c: 47 0f 10 04 aa               	movups	(%r10,%r13,4), %xmm8
     421: 44 0f 59 c7                  	mulps	%xmm7, %xmm8
     425: 45 0f 58 c1                  	addps	%xmm9, %xmm8
     429: 47 0f 11 04 ac               	movups	%xmm8, (%r12,%r13,4)
     42e: 49 8d 4d 04                  	leaq	0x4(%r13), %rcx
     432: 49 83 c5 08                  	addq	$0x8, %r13
     436: 49 39 dd                     	cmpq	%rbx, %r13
     439: 49 89 cd                     	movq	%rcx, %r13
     43c: 76 b2                        	jbe	0x3f0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x3d0>
     43e: 49 89 de                     	movq	%rbx, %r14
     441: 4d 29 ee                     	subq	%r13, %r14
     444: 0f 86 d6 fd ff ff            	jbe	0x220 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x200>
     44a: 49 83 fe 04                  	cmpq	$0x4, %r14
     44e: 0f 82 89 00 00 00            	jb	0x4dd <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x4bd>
     454: 4c 89 b5 48 ff ff ff         	movq	%r14, -0xb8(%rbp)
     45b: 49 83 e6 fc                  	andq	$-0x4, %r14
     45f: 4b 8d 0c 2e                  	leaq	(%r14,%r13), %rcx
     463: 48 89 8d 40 ff ff ff         	movq	%rcx, -0xc0(%rbp)
     46a: 4f 8d 04 aa                  	leaq	(%r10,%r13,4), %r8
     46e: 4b 8d 3c ab                  	leaq	(%r11,%r13,4), %rdi
     472: 4b 8d 0c af                  	leaq	(%r15,%r13,4), %rcx
     476: 4e 8d 0c ae                  	leaq	(%rsi,%r13,4), %r9
     47a: 4f 8d 2c ac                  	leaq	(%r12,%r13,4), %r13
     47e: 31 d2                        	xorl	%edx, %edx
     480: 45 0f 10 44 95 00            	movups	(%r13,%rdx,4), %xmm8
     486: 45 0f 10 0c 91               	movups	(%r9,%rdx,4), %xmm9
     48b: 44 0f 59 cc                  	mulps	%xmm4, %xmm9
     48f: 45 0f 58 c8                  	addps	%xmm8, %xmm9
     493: 44 0f 10 04 91               	movups	(%rcx,%rdx,4), %xmm8
     498: 44 0f 59 c5                  	mulps	%xmm5, %xmm8
     49c: 45 0f 58 c1                  	addps	%xmm9, %xmm8
     4a0: 44 0f 10 0c 97               	movups	(%rdi,%rdx,4), %xmm9
     4a5: 44 0f 59 ce                  	mulps	%xmm6, %xmm9
     4a9: 45 0f 58 c8                  	addps	%xmm8, %xmm9
     4ad: 45 0f 10 04 90               	movups	(%r8,%rdx,4), %xmm8
     4b2: 44 0f 59 c7                  	mulps	%xmm7, %xmm8
     4b6: 45 0f 58 c1                  	addps	%xmm9, %xmm8
     4ba: 45 0f 11 44 95 00            	movups	%xmm8, (%r13,%rdx,4)
     4c0: 48 83 c2 04                  	addq	$0x4, %rdx
     4c4: 49 39 d6                     	cmpq	%rdx, %r14
     4c7: 75 b7                        	jne	0x480 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x460>
     4c9: 4c 39 b5 48 ff ff ff         	cmpq	%r14, -0xb8(%rbp)
     4d0: 4c 8b ad 40 ff ff ff         	movq	-0xc0(%rbp), %r13
     4d7: 0f 84 43 fd ff ff            	je	0x220 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x200>
     4dd: 48 89 da                     	movq	%rbx, %rdx
     4e0: 4c 29 ea                     	subq	%r13, %rdx
     4e3: 4f 8d 04 aa                  	leaq	(%r10,%r13,4), %r8
     4e7: 4b 8d 3c ab                  	leaq	(%r11,%r13,4), %rdi
     4eb: 4b 8d 0c af                  	leaq	(%r15,%r13,4), %rcx
     4ef: 4e 8d 0c ae                  	leaq	(%rsi,%r13,4), %r9
     4f3: 4f 8d 34 ac                  	leaq	(%r12,%r13,4), %r14
     4f7: 45 31 ed                     	xorl	%r13d, %r13d
     4fa: 66 0f 1f 44 00 00            	nopw	(%rax,%rax)
     500: f3 43 0f 10 24 a9            	movss	(%r9,%r13,4), %xmm4
     506: f3 0f 59 e0                  	mulss	%xmm0, %xmm4
     50a: f3 43 0f 58 24 ae            	addss	(%r14,%r13,4), %xmm4
     510: f3 42 0f 10 2c a9            	movss	(%rcx,%r13,4), %xmm5
     516: f3 0f 59 e9                  	mulss	%xmm1, %xmm5
     51a: f3 0f 58 ec                  	addss	%xmm4, %xmm5
     51e: f3 42 0f 10 24 af            	movss	(%rdi,%r13,4), %xmm4
     524: f3 0f 59 e2                  	mulss	%xmm2, %xmm4
     528: f3 0f 58 e5                  	addss	%xmm5, %xmm4
     52c: f3 43 0f 10 2c a8            	movss	(%r8,%r13,4), %xmm5
     532: f3 0f 59 eb                  	mulss	%xmm3, %xmm5
     536: f3 0f 58 ec                  	addss	%xmm4, %xmm5
     53a: f3 43 0f 11 2c ae            	movss	%xmm5, (%r14,%r13,4)
     540: 49 ff c5                     	incq	%r13
     543: 4c 39 ea                     	cmpq	%r13, %rdx
     546: 75 b8                        	jne	0x500 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x4e0>
     548: e9 d3 fc ff ff               	jmp	0x220 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x200>
     54d: 0f 1f 00                     	nopl	(%rax)
     550: 48 89 fe                     	movq	%rdi, %rsi
     553: 49 0f af f1                  	imulq	%r9, %rsi
     557: 48 8b 4d 80                  	movq	-0x80(%rbp), %rcx
     55b: 4c 8d 14 31                  	leaq	(%rcx,%rsi), %r10
     55f: 48 03 75 c8                  	addq	-0x38(%rbp), %rsi
     563: eb 21                        	jmp	0x586 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x566>
     565: 66 66 2e 0f 1f 84 00 00 00 00 00     	nopw	%cs:(%rax,%rax)
     570: 4d 89 c1                     	movq	%r8, %r9
     573: 49 ff c1                     	incq	%r9
     576: 49 01 fa                     	addq	%rdi, %r10
     579: 48 01 fe                     	addq	%rdi, %rsi
     57c: 4c 3b 4d d0                  	cmpq	-0x30(%rbp), %r9
     580: 0f 84 7a fb ff ff            	je	0x100 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0xe0>
     586: 4d 89 c8                     	movq	%r9, %r8
     589: 48 8b 4d 90                  	movq	-0x70(%rbp), %rcx
     58d: f3 42 0f 10 04 89            	movss	(%rcx,%r9,4), %xmm0
     593: 0f 28 c8                     	movaps	%xmm0, %xmm1
     596: 0f c6 c8 00                  	shufps	$0x0, %xmm0, %xmm1      ## xmm1 = xmm1[0,0],xmm0[0,0]
     59a: 4d 89 d7                     	movq	%r10, %r15
     59d: 4c 8b 6d a0                  	movq	-0x60(%rbp), %r13
     5a1: 49 89 db                     	movq	%rbx, %r11
     5a4: 31 c9                        	xorl	%ecx, %ecx
     5a6: 66 2e 0f 1f 84 00 00 00 00 00	nopw	%cs:(%rax,%rax)
     5b0: 49 89 ce                     	movq	%rcx, %r14
     5b3: 41 0f 10 55 f0               	movups	-0x10(%r13), %xmm2
     5b8: 41 0f 10 5f f0               	movups	-0x10(%r15), %xmm3
     5bd: 0f 59 d9                     	mulps	%xmm1, %xmm3
     5c0: 0f 58 da                     	addps	%xmm2, %xmm3
     5c3: 41 0f 11 5d f0               	movups	%xmm3, -0x10(%r13)
     5c8: 48 83 c1 04                  	addq	$0x4, %rcx
     5cc: 49 83 c3 fc                  	addq	$-0x4, %r11
     5d0: 49 83 c5 10                  	addq	$0x10, %r13
     5d4: 49 83 c7 10                  	addq	$0x10, %r15
     5d8: 49 8d 56 08                  	leaq	0x8(%r14), %rdx
     5dc: 48 39 da                     	cmpq	%rbx, %rdx
     5df: 76 cf                        	jbe	0x5b0 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x590>
     5e1: 49 89 d9                     	movq	%rbx, %r9
     5e4: 49 29 c9                     	subq	%rcx, %r9
     5e7: 76 87                        	jbe	0x570 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x550>
     5e9: 49 83 f9 08                  	cmpq	$0x8, %r9
     5ed: 73 11                        	jae	0x600 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x5e0>
     5ef: 49 89 cb                     	movq	%rcx, %r11
     5f2: eb 7c                        	jmp	0x670 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x650>
     5f4: 66 66 66 2e 0f 1f 84 00 00 00 00 00  	nopw	%cs:(%rax,%rax)
     600: 4c 89 ca                     	movq	%r9, %rdx
     603: 48 83 e2 f8                  	andq	$-0x8, %rdx
     607: 49 83 e3 f8                  	andq	$-0x8, %r11
     60b: 49 01 cb                     	addq	%rcx, %r11
     60e: 48 8b 8d 50 ff ff ff         	movq	-0xb0(%rbp), %rcx
     615: 4c 29 f1                     	subq	%r14, %rcx
     618: 48 83 e1 f8                  	andq	$-0x8, %rcx
     61c: 31 ff                        	xorl	%edi, %edi
     61e: 66 90                        	nop
     620: 41 0f 10 54 bf f0            	movups	-0x10(%r15,%rdi,4), %xmm2
     626: 41 0f 10 1c bf               	movups	(%r15,%rdi,4), %xmm3
     62b: 41 0f 10 64 bd f0            	movups	-0x10(%r13,%rdi,4), %xmm4
     631: 41 0f 10 6c bd 00            	movups	(%r13,%rdi,4), %xmm5
     637: 0f 59 d1                     	mulps	%xmm1, %xmm2
     63a: 0f 58 d4                     	addps	%xmm4, %xmm2
     63d: 0f 59 d9                     	mulps	%xmm1, %xmm3
     640: 0f 58 dd                     	addps	%xmm5, %xmm3
     643: 41 0f 11 54 bd f0            	movups	%xmm2, -0x10(%r13,%rdi,4)
     649: 41 0f 11 5c bd 00            	movups	%xmm3, (%r13,%rdi,4)
     64f: 48 83 c7 08                  	addq	$0x8, %rdi
     653: 48 39 f9                     	cmpq	%rdi, %rcx
     656: 75 c8                        	jne	0x620 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x600>
     658: 49 39 d1                     	cmpq	%rdx, %r9
     65b: 48 8b 7d 98                  	movq	-0x68(%rbp), %rdi
     65f: 0f 84 0b ff ff ff            	je	0x570 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x550>
     665: 66 66 2e 0f 1f 84 00 00 00 00 00     	nopw	%cs:(%rax,%rax)
     670: f3 42 0f 10 0c 9e            	movss	(%rsi,%r11,4), %xmm1
     676: f3 0f 59 c8                  	mulss	%xmm0, %xmm1
     67a: f3 43 0f 58 0c 9c            	addss	(%r12,%r11,4), %xmm1
     680: f3 43 0f 11 0c 9c            	movss	%xmm1, (%r12,%r11,4)
     686: 49 ff c3                     	incq	%r11
     689: 4c 39 db                     	cmpq	%r11, %rbx
     68c: 75 e2                        	jne	0x670 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x650>
     68e: e9 dd fe ff ff               	jmp	0x570 <__ZN4lab212_GLOBAL__N_116matmul_simd_implEPKfS2_Pfmmm+0x550>
     693: 48 81 c4 a8 00 00 00         	addq	$0xa8, %rsp
     69a: 5b                           	popq	%rbx
     69b: 41 5c                        	popq	%r12
     69d: 41 5d                        	popq	%r13
     69f: 41 5e                        	popq	%r14
     6a1: 41 5f                        	popq	%r15
     6a3: 5d                           	popq	%rbp
     6a4: c3                           	retq
     6a5: 66 66 2e 0f 1f 84 00 00 00 00 00     	nopw	%cs:(%rax,%rax)

00000000000006b0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm>:
     6b0: 55                           	pushq	%rbp
     6b1: 48 89 e5                     	movq	%rsp, %rbp
     6b4: 5d                           	popq	%rbp
     6b5: e9 00 00 00 00               	jmp	0x6ba <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0xa>
     6ba: 66 0f 1f 44 00 00            	nopw	(%rax,%rax)

00000000000006c0 <__ZN4lab219active_simd_backendEv>:
     6c0: 55                           	pushq	%rbp
     6c1: 48 89 e5                     	movq	%rsp, %rbp
     6c4: 48 8d 05 02 00 00 00         	leaq	0x2(%rip), %rax         ## 0x6cd <__ZN4lab219active_simd_backendEv+0xd>
     6cb: 5d                           	popq	%rbp
     6cc: c3                           	retq
