
build/x86_64/simd_avx2.o:	file format mach-o 64-bit x86-64

Disassembly of section __TEXT,__text:

0000000000000000 <__ZN4lab217matmul_simd_fixedEPKfS1_Pf>:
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
      1b: e8 00 00 00 00               	callq	0x20 <__ZN4lab217matmul_simd_fixedEPKfS1_Pf+0x20>
      20: 49 81 c6 20 48 00 00         	addq	$0x4820, %r14           ## imm = 0x4820
      27: 48 83 c3 20                  	addq	$0x20, %rbx
      2b: 31 c0                        	xorl	%eax, %eax
      2d: 0f 1f 00                     	nopl	(%rax)
      30: 48 8d 0c 40                  	leaq	(%rax,%rax,2), %rcx
      34: 48 c1 e1 0b                  	shlq	$0xb, %rcx
      38: 4c 01 f9                     	addq	%r15, %rcx
      3b: bf 04 00 00 00               	movl	$0x4, %edi
      40: 4c 89 f2                     	movq	%r14, %rdx
      43: 31 f6                        	xorl	%esi, %esi
      45: 66 66 2e 0f 1f 84 00 00 00 00 00     	nopw	%cs:(%rax,%rax)
      50: c4 e2 7d 18 04 b1            	vbroadcastss	(%rcx,%rsi,4), %ymm0
      56: c4 e2 7d 18 4c b1 04         	vbroadcastss	0x4(%rcx,%rsi,4), %ymm1
      5d: c4 e2 7d 18 54 b1 08         	vbroadcastss	0x8(%rcx,%rsi,4), %ymm2
      64: c4 e2 7d 18 5c b1 0c         	vbroadcastss	0xc(%rcx,%rsi,4), %ymm3
      6b: 48 89 fe                     	movq	%rdi, %rsi
      6e: 31 ff                        	xorl	%edi, %edi
      70: c5 fc 10 a4 ba e0 b7 ff ff   	vmovups	-0x4820(%rdx,%rdi,4), %ymm4
      79: c5 fc 10 ac ba 00 b8 ff ff   	vmovups	-0x4800(%rdx,%rdi,4), %ymm5
      82: c4 e2 7d a8 64 bb e0         	vfmadd213ps	-0x20(%rbx,%rdi,4), %ymm0, %ymm4 ## ymm4 = (ymm0 * ymm4) + mem
      89: c4 e2 7d a8 2c bb            	vfmadd213ps	(%rbx,%rdi,4), %ymm0, %ymm5 ## ymm5 = (ymm0 * ymm5) + mem
      8f: c4 e2 75 b8 a4 ba e0 cf ff ff	vfmadd231ps	-0x3020(%rdx,%rdi,4), %ymm1, %ymm4 ## ymm4 = (ymm1 * mem) + ymm4
      99: c4 e2 75 b8 ac ba 00 d0 ff ff	vfmadd231ps	-0x3000(%rdx,%rdi,4), %ymm1, %ymm5 ## ymm5 = (ymm1 * mem) + ymm5
      a3: c4 e2 6d b8 a4 ba e0 e7 ff ff	vfmadd231ps	-0x1820(%rdx,%rdi,4), %ymm2, %ymm4 ## ymm4 = (ymm2 * mem) + ymm4
      ad: c4 e2 6d b8 ac ba 00 e8 ff ff	vfmadd231ps	-0x1800(%rdx,%rdi,4), %ymm2, %ymm5 ## ymm5 = (ymm2 * mem) + ymm5
      b7: c4 e2 65 b8 64 ba e0         	vfmadd231ps	-0x20(%rdx,%rdi,4), %ymm3, %ymm4 ## ymm4 = (ymm3 * mem) + ymm4
      be: c4 e2 65 b8 2c ba            	vfmadd231ps	(%rdx,%rdi,4), %ymm3, %ymm5 ## ymm5 = (ymm3 * mem) + ymm5
      c4: c5 fc 11 64 bb e0            	vmovups	%ymm4, -0x20(%rbx,%rdi,4)
      ca: c5 fc 11 2c bb               	vmovups	%ymm5, (%rbx,%rdi,4)
      cf: 48 83 c7 10                  	addq	$0x10, %rdi
      d3: 48 81 ff 00 06 00 00         	cmpq	$0x600, %rdi            ## imm = 0x600
      da: 72 94                        	jb	0x70 <__ZN4lab217matmul_simd_fixedEPKfS1_Pf+0x70>
      dc: 48 8d 7e 04                  	leaq	0x4(%rsi), %rdi
      e0: 48 81 c2 00 60 00 00         	addq	$0x6000, %rdx           ## imm = 0x6000
      e7: 48 81 fe 00 06 00 00         	cmpq	$0x600, %rsi            ## imm = 0x600
      ee: 0f 82 5c ff ff ff            	jb	0x50 <__ZN4lab217matmul_simd_fixedEPKfS1_Pf+0x50>
      f4: 48 ff c0                     	incq	%rax
      f7: 48 81 c3 00 18 00 00         	addq	$0x1800, %rbx           ## imm = 0x1800
      fe: 48 3d 00 06 00 00            	cmpq	$0x600, %rax            ## imm = 0x600
     104: 0f 85 26 ff ff ff            	jne	0x30 <__ZN4lab217matmul_simd_fixedEPKfS1_Pf+0x30>
     10a: 48 83 c4 08                  	addq	$0x8, %rsp
     10e: 5b                           	popq	%rbx
     10f: 41 5e                        	popq	%r14
     111: 41 5f                        	popq	%r15
     113: 5d                           	popq	%rbp
     114: c5 f8 77                     	vzeroupper
     117: c3                           	retq
     118: 0f 1f 84 00 00 00 00 00      	nopl	(%rax,%rax)

0000000000000120 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm>:
     120: 55                           	pushq	%rbp
     121: 48 89 e5                     	movq	%rsp, %rbp
     124: 41 57                        	pushq	%r15
     126: 41 56                        	pushq	%r14
     128: 41 55                        	pushq	%r13
     12a: 41 54                        	pushq	%r12
     12c: 53                           	pushq	%rbx
     12d: 48 81 ec b8 00 00 00         	subq	$0xb8, %rsp
     134: 4c 89 cb                     	movq	%r9, %rbx
     137: 4d 89 c7                     	movq	%r8, %r15
     13a: 49 89 ce                     	movq	%rcx, %r14
     13d: 48 89 75 c8                  	movq	%rsi, -0x38(%rbp)
     141: 48 89 7d 98                  	movq	%rdi, -0x68(%rbp)
     145: 48 89 ce                     	movq	%rcx, %rsi
     148: 49 0f af f1                  	imulq	%r9, %rsi
     14c: 48 c1 e6 02                  	shlq	$0x2, %rsi
     150: 48 89 55 a0                  	movq	%rdx, -0x60(%rbp)
     154: 48 89 d7                     	movq	%rdx, %rdi
     157: e8 00 00 00 00               	callq	0x15c <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x3c>
     15c: 4c 89 b5 40 ff ff ff         	movq	%r14, -0xc0(%rbp)
     163: 4d 85 f6                     	testq	%r14, %r14
     166: 0f 84 c1 06 00 00            	je	0x82d <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x70d>
     16c: 89 d8                        	movl	%ebx, %eax
     16e: 83 e0 03                     	andl	$0x3, %eax
     171: 48 89 45 88                  	movq	%rax, -0x78(%rbp)
     175: 48 8d 43 ff                  	leaq	-0x1(%rbx), %rax
     179: c4 e1 f9 6e c0               	vmovq	%rax, %xmm0
     17e: c4 e2 7d 59 c0               	vpbroadcastq	%xmm0, %ymm0
     183: 48 89 d8                     	movq	%rbx, %rax
     186: 48 c1 e0 04                  	shlq	$0x4, %rax
     18a: 48 89 85 28 ff ff ff         	movq	%rax, -0xd8(%rbp)
     191: 4c 8b 6d a0                  	movq	-0x60(%rbp), %r13
     195: 49 8d 55 20                  	leaq	0x20(%r13), %rdx
     199: 48 8d 3c 9d 00 00 00 00      	leaq	(,%rbx,4), %rdi
     1a1: 48 8d 04 5b                  	leaq	(%rbx,%rbx,2), %rax
     1a5: 48 8b 4d c8                  	movq	-0x38(%rbp), %rcx
     1a9: 48 8d 04 81                  	leaq	(%rcx,%rax,4), %rax
     1ad: 48 89 85 50 ff ff ff         	movq	%rax, -0xb0(%rbp)
     1b4: 48 8d 04 d9                  	leaq	(%rcx,%rbx,8), %rax
     1b8: 48 89 85 58 ff ff ff         	movq	%rax, -0xa8(%rbp)
     1bf: 48 8d 04 99                  	leaq	(%rcx,%rbx,4), %rax
     1c3: 48 89 85 60 ff ff ff         	movq	%rax, -0xa0(%rbp)
     1ca: 49 8d 45 60                  	leaq	0x60(%r13), %rax
     1ce: 48 89 45 80                  	movq	%rax, -0x80(%rbp)
     1d2: 48 8d 41 60                  	leaq	0x60(%rcx), %rax
     1d6: 48 89 85 68 ff ff ff         	movq	%rax, -0x98(%rbp)
     1dd: 48 8d 43 f8                  	leaq	-0x8(%rbx), %rax
     1e1: 48 89 85 30 ff ff ff         	movq	%rax, -0xd0(%rbp)
     1e8: 48 89 d8                     	movq	%rbx, %rax
     1eb: 48 83 e0 fc                  	andq	$-0x4, %rax
     1ef: 48 83 c0 f8                  	addq	$-0x8, %rax
     1f3: 48 89 85 38 ff ff ff         	movq	%rax, -0xc8(%rbp)
     1fa: 4a 8d 04 bd 00 00 00 00      	leaq	(,%r15,4), %rax
     202: 48 89 85 48 ff ff ff         	movq	%rax, -0xb8(%rbp)
     209: c4 e2 7d 59 0d 4e 06 00 00   	vpbroadcastq	0x64e(%rip), %ymm1 ## 0x860 <__ZN4lab219active_simd_backendEv+0x10>
     212: 31 c0                        	xorl	%eax, %eax
     214: c5 fd ef c1                  	vpxor	%ymm1, %ymm0, %ymm0
     218: c5 fd 6f 0d 60 06 00 00      	vmovdqa	0x660(%rip), %ymm1      ## 0x880 <__ZN4lab219active_simd_backendEv+0x30>
     220: c4 e2 75 37 c8               	vpcmpgtq	%ymm0, %ymm1, %ymm1
     225: c5 fd 6f 15 73 06 00 00      	vmovdqa	0x673(%rip), %ymm2      ## 0x8a0 <__ZN4lab219active_simd_backendEv+0x50>
     22d: c4 e2 6d 37 c0               	vpcmpgtq	%ymm0, %ymm2, %ymm0
     232: c5 f5 6b c0                  	vpackssdw	%ymm0, %ymm1, %ymm0
     236: c5 f5 76 c9                  	vpcmpeqd	%ymm1, %ymm1, %ymm1
     23a: c5 fd ef c1                  	vpxor	%ymm1, %ymm0, %ymm0
     23e: c4 e3 7d 39 c1 01            	vextracti128	$0x1, %ymm0, %xmm1
     244: 48 8b 4d 98                  	movq	-0x68(%rbp), %rcx
     248: 48 89 4d b8                  	movq	%rcx, -0x48(%rbp)
     24c: 4c 89 7d b0                  	movq	%r15, -0x50(%rbp)
     250: 48 89 bd 78 ff ff ff         	movq	%rdi, -0x88(%rbp)
     257: eb 34                        	jmp	0x28d <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x16d>
     259: 0f 1f 80 00 00 00 00         	nopl	(%rax)
     260: 48 8b 45 90                  	movq	-0x70(%rbp), %rax
     264: 48 ff c0                     	incq	%rax
     267: 48 01 fa                     	addq	%rdi, %rdx
     26a: 49 01 fd                     	addq	%rdi, %r13
     26d: 48 01 7d 80                  	addq	%rdi, -0x80(%rbp)
     271: 48 8b 4d b8                  	movq	-0x48(%rbp), %rcx
     275: 48 03 8d 48 ff ff ff         	addq	-0xb8(%rbp), %rcx
     27c: 48 89 4d b8                  	movq	%rcx, -0x48(%rbp)
     280: 48 3b 85 40 ff ff ff         	cmpq	-0xc0(%rbp), %rax
     287: 0f 84 a0 05 00 00            	je	0x82d <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x70d>
     28d: 48 89 45 90                  	movq	%rax, -0x70(%rbp)
     291: 49 0f af c7                  	imulq	%r15, %rax
     295: 48 8b 4d 98                  	movq	-0x68(%rbp), %rcx
     299: 48 8d 04 81                  	leaq	(%rcx,%rax,4), %rax
     29d: 48 89 85 70 ff ff ff         	movq	%rax, -0x90(%rbp)
     2a4: 49 83 ff 04                  	cmpq	$0x4, %r15
     2a8: 0f 83 82 00 00 00            	jae	0x330 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x210>
     2ae: 45 31 c0                     	xorl	%r8d, %r8d
     2b1: 4d 39 f8                     	cmpq	%r15, %r8
     2b4: 73 aa                        	jae	0x260 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x140>
     2b6: 48 83 fb 08                  	cmpq	$0x8, %rbx
     2ba: 0f 83 90 03 00 00            	jae	0x650 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x530>
     2c0: 48 85 db                     	testq	%rbx, %rbx
     2c3: 74 9b                        	je	0x260 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x140>
     2c5: 48 8b 45 90                  	movq	-0x70(%rbp), %rax
     2c9: 48 0f af c3                  	imulq	%rbx, %rax
     2cd: 48 8b 4d a0                  	movq	-0x60(%rbp), %rcx
     2d1: 48 8d 04 81                  	leaq	(%rcx,%rax,4), %rax
     2d5: 48 89 f9                     	movq	%rdi, %rcx
     2d8: 49 0f af c8                  	imulq	%r8, %rcx
     2dc: 48 03 4d c8                  	addq	-0x38(%rbp), %rcx
     2e0: c5 f9 6b d1                  	vpackssdw	%xmm1, %xmm0, %xmm2
     2e4: c5 f9 70 d2 d8               	vpshufd	$0xd8, %xmm2, %xmm2     ## xmm2 = xmm2[0,2,1,3]
     2e9: c4 e2 7d 33 d2               	vpmovzxwd	%xmm2, %ymm2    ## ymm2 = xmm2[0],zero,xmm2[1],zero,xmm2[2],zero,xmm2[3],zero,xmm2[4],zero,xmm2[5],zero,xmm2[6],zero,xmm2[7],zero
     2ee: 48 8b 75 b8                  	movq	-0x48(%rbp), %rsi
     2f2: c4 a2 7d 18 1c 86            	vbroadcastss	(%rsi,%r8,4), %ymm3
     2f8: c5 ed 72 f2 1f               	vpslld	$0x1f, %ymm2, %ymm2
     2fd: c4 e2 6d 2c 21               	vmaskmovps	(%rcx), %ymm2, %ymm4
     302: c4 e2 6d 2c 28               	vmaskmovps	(%rax), %ymm2, %ymm5
     307: c4 e2 65 b8 ec               	vfmadd231ps	%ymm4, %ymm3, %ymm5 ## ymm5 = (ymm3 * ymm4) + ymm5
     30c: c4 e2 6d 2e 28               	vmaskmovps	%ymm5, %ymm2, (%rax)
     311: 49 ff c0                     	incq	%r8
     314: 48 01 f9                     	addq	%rdi, %rcx
     317: 4d 39 c7                     	cmpq	%r8, %r15
     31a: 75 c4                        	jne	0x2e0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x1c0>
     31c: e9 3f ff ff ff               	jmp	0x260 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x140>
     321: 66 66 66 66 66 66 2e 0f 1f 84 00 00 00 00 00 	nopw	%cs:(%rax,%rax)
     330: b9 04 00 00 00               	movl	$0x4, %ecx
     335: 4c 8b b5 60 ff ff ff         	movq	-0xa0(%rbp), %r14
     33c: 4c 8b 9d 58 ff ff ff         	movq	-0xa8(%rbp), %r11
     343: 4c 8b 8d 50 ff ff ff         	movq	-0xb0(%rbp), %r9
     34a: 4c 8b 65 c8                  	movq	-0x38(%rbp), %r12
     34e: 45 31 c0                     	xorl	%r8d, %r8d
     351: eb 3c                        	jmp	0x38f <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x26f>
     353: 66 66 66 66 2e 0f 1f 84 00 00 00 00 00       	nopw	%cs:(%rax,%rax)
     360: 4c 8b 45 a8                  	movq	-0x58(%rbp), %r8
     364: 49 8d 48 04                  	leaq	0x4(%r8), %rcx
     368: 48 8b 85 28 ff ff ff         	movq	-0xd8(%rbp), %rax
     36f: 49 01 c4                     	addq	%rax, %r12
     372: 49 01 c1                     	addq	%rax, %r9
     375: 49 01 c3                     	addq	%rax, %r11
     378: 4c 8b 75 d0                  	movq	-0x30(%rbp), %r14
     37c: 49 01 c6                     	addq	%rax, %r14
     37f: 4c 39 f9                     	cmpq	%r15, %rcx
     382: 48 8b bd 78 ff ff ff         	movq	-0x88(%rbp), %rdi
     389: 0f 87 22 ff ff ff            	ja	0x2b1 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x191>
     38f: 48 8b b5 70 ff ff ff         	movq	-0x90(%rbp), %rsi
     396: c4 a2 7d 18 14 86            	vbroadcastss	(%rsi,%r8,4), %ymm2
     39c: c4 a2 7d 18 5c 86 04         	vbroadcastss	0x4(%rsi,%r8,4), %ymm3
     3a3: c4 a2 7d 18 64 86 08         	vbroadcastss	0x8(%rsi,%r8,4), %ymm4
     3aa: c4 a2 7d 18 6c 86 0c         	vbroadcastss	0xc(%rsi,%r8,4), %ymm5
     3b1: 49 89 c8                     	movq	%rcx, %r8
     3b4: 48 83 fb 10                  	cmpq	$0x10, %rbx
     3b8: 73 06                        	jae	0x3c0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x2a0>
     3ba: 45 31 d2                     	xorl	%r10d, %r10d
     3bd: eb 78                        	jmp	0x437 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x317>
     3bf: 90                           	nop
     3c0: 31 c9                        	xorl	%ecx, %ecx
     3c2: 66 66 66 66 66 2e 0f 1f 84 00 00 00 00 00    	nopw	%cs:(%rax,%rax)
     3d0: 49 8d 04 8c                  	leaq	(%r12,%rcx,4), %rax
     3d4: c4 c1 7c 10 34 8c            	vmovups	(%r12,%rcx,4), %ymm6
     3da: c4 c1 7c 10 7c 8c 20         	vmovups	0x20(%r12,%rcx,4), %ymm7
     3e1: c4 e2 6d a8 74 8a e0         	vfmadd213ps	-0x20(%rdx,%rcx,4), %ymm2, %ymm6 ## ymm6 = (ymm2 * ymm6) + mem
     3e8: c4 e2 6d a8 3c 8a            	vfmadd213ps	(%rdx,%rcx,4), %ymm2, %ymm7 ## ymm7 = (ymm2 * ymm7) + mem
     3ee: c4 e2 65 b8 34 98            	vfmadd231ps	(%rax,%rbx,4), %ymm3, %ymm6 ## ymm6 = (ymm3 * mem) + ymm6
     3f4: c4 e2 65 b8 7c 98 20         	vfmadd231ps	0x20(%rax,%rbx,4), %ymm3, %ymm7 ## ymm7 = (ymm3 * mem) + ymm7
     3fb: 48 8d 34 3f                  	leaq	(%rdi,%rdi), %rsi
     3ff: 48 01 c6                     	addq	%rax, %rsi
     402: c4 e2 5d b8 34 d8            	vfmadd231ps	(%rax,%rbx,8), %ymm4, %ymm6 ## ymm6 = (ymm4 * mem) + ymm6
     408: c4 e2 5d b8 7c d8 20         	vfmadd231ps	0x20(%rax,%rbx,8), %ymm4, %ymm7 ## ymm7 = (ymm4 * mem) + ymm7
     40f: c4 e2 55 b8 34 9e            	vfmadd231ps	(%rsi,%rbx,4), %ymm5, %ymm6 ## ymm6 = (ymm5 * mem) + ymm6
     415: c4 e2 55 b8 7c 9e 20         	vfmadd231ps	0x20(%rsi,%rbx,4), %ymm5, %ymm7 ## ymm7 = (ymm5 * mem) + ymm7
     41c: c5 fc 11 74 8a e0            	vmovups	%ymm6, -0x20(%rdx,%rcx,4)
     422: c5 fc 11 3c 8a               	vmovups	%ymm7, (%rdx,%rcx,4)
     427: 4c 8d 51 10                  	leaq	0x10(%rcx), %r10
     42b: 48 83 c1 20                  	addq	$0x20, %rcx
     42f: 48 39 d9                     	cmpq	%rbx, %rcx
     432: 4c 89 d1                     	movq	%r10, %rcx
     435: 76 99                        	jbe	0x3d0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x2b0>
     437: 4c 89 45 a8                  	movq	%r8, -0x58(%rbp)
     43b: 4c 89 d0                     	movq	%r10, %rax
     43e: 48 83 c8 08                  	orq	$0x8, %rax
     442: 48 39 d8                     	cmpq	%rbx, %rax
     445: 77 3f                        	ja	0x486 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x366>
     447: 66 0f 1f 84 00 00 00 00 00   	nopw	(%rax,%rax)
     450: c4 81 7c 10 34 94            	vmovups	(%r12,%r10,4), %ymm6
     456: c4 82 6d a8 74 95 00         	vfmadd213ps	(%r13,%r10,4), %ymm2, %ymm6 ## ymm6 = (ymm2 * ymm6) + mem
     45d: c4 82 65 b8 34 96            	vfmadd231ps	(%r14,%r10,4), %ymm3, %ymm6 ## ymm6 = (ymm3 * mem) + ymm6
     463: c4 82 5d b8 34 93            	vfmadd231ps	(%r11,%r10,4), %ymm4, %ymm6 ## ymm6 = (ymm4 * mem) + ymm6
     469: c4 82 55 b8 34 91            	vfmadd231ps	(%r9,%r10,4), %ymm5, %ymm6 ## ymm6 = (ymm5 * mem) + ymm6
     46f: c4 81 7c 11 74 95 00         	vmovups	%ymm6, (%r13,%r10,4)
     476: 49 8d 42 08                  	leaq	0x8(%r10), %rax
     47a: 49 83 c2 10                  	addq	$0x10, %r10
     47e: 49 39 da                     	cmpq	%rbx, %r10
     481: 49 89 c2                     	movq	%rax, %r10
     484: 76 ca                        	jbe	0x450 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x330>
     486: 4c 89 75 d0                  	movq	%r14, -0x30(%rbp)
     48a: 48 89 d8                     	movq	%rbx, %rax
     48d: 4c 29 d0                     	subq	%r10, %rax
     490: 0f 86 ca fe ff ff            	jbe	0x360 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x240>
     496: 48 83 f8 03                  	cmpq	$0x3, %rax
     49a: 77 14                        	ja	0x4b0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x390>
     49c: 4c 89 d1                     	movq	%r10, %rcx
     49f: e9 37 01 00 00               	jmp	0x5db <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x4bb>
     4a4: 66 66 66 2e 0f 1f 84 00 00 00 00 00  	nopw	%cs:(%rax,%rax)
     4b0: 48 83 f8 10                  	cmpq	$0x10, %rax
     4b4: 48 89 45 c0                  	movq	%rax, -0x40(%rbp)
     4b8: 73 08                        	jae	0x4c2 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x3a2>
     4ba: 45 31 f6                     	xorl	%r14d, %r14d
     4bd: e9 9c 00 00 00               	jmp	0x55e <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x43e>
     4c2: 49 89 c6                     	movq	%rax, %r14
     4c5: 49 83 e6 f0                  	andq	$-0x10, %r14
     4c9: 4a 8d 0c 92                  	leaq	(%rdx,%r10,4), %rcx
     4cd: 4f 8d 04 91                  	leaq	(%r9,%r10,4), %r8
     4d1: 4f 8d 3c 94                  	leaq	(%r12,%r10,4), %r15
     4d5: 4b 8d 34 93                  	leaq	(%r11,%r10,4), %rsi
     4d9: 48 8b 45 d0                  	movq	-0x30(%rbp), %rax
     4dd: 4a 8d 3c 90                  	leaq	(%rax,%r10,4), %rdi
     4e1: 31 c0                        	xorl	%eax, %eax
     4e3: 66 66 66 66 2e 0f 1f 84 00 00 00 00 00       	nopw	%cs:(%rax,%rax)
     4f0: c4 c1 7c 10 34 87            	vmovups	(%r15,%rax,4), %ymm6
     4f6: c4 c1 7c 10 7c 87 20         	vmovups	0x20(%r15,%rax,4), %ymm7
     4fd: c4 e2 6d a8 74 81 e0         	vfmadd213ps	-0x20(%rcx,%rax,4), %ymm2, %ymm6 ## ymm6 = (ymm2 * ymm6) + mem
     504: c4 e2 6d a8 3c 81            	vfmadd213ps	(%rcx,%rax,4), %ymm2, %ymm7 ## ymm7 = (ymm2 * ymm7) + mem
     50a: c4 e2 65 b8 34 87            	vfmadd231ps	(%rdi,%rax,4), %ymm3, %ymm6 ## ymm6 = (ymm3 * mem) + ymm6
     510: c4 e2 65 b8 7c 87 20         	vfmadd231ps	0x20(%rdi,%rax,4), %ymm3, %ymm7 ## ymm7 = (ymm3 * mem) + ymm7
     517: c4 e2 5d b8 34 86            	vfmadd231ps	(%rsi,%rax,4), %ymm4, %ymm6 ## ymm6 = (ymm4 * mem) + ymm6
     51d: c4 e2 5d b8 7c 86 20         	vfmadd231ps	0x20(%rsi,%rax,4), %ymm4, %ymm7 ## ymm7 = (ymm4 * mem) + ymm7
     524: c4 c2 55 b8 34 80            	vfmadd231ps	(%r8,%rax,4), %ymm5, %ymm6 ## ymm6 = (ymm5 * mem) + ymm6
     52a: c4 c2 55 b8 7c 80 20         	vfmadd231ps	0x20(%r8,%rax,4), %ymm5, %ymm7 ## ymm7 = (ymm5 * mem) + ymm7
     531: c5 fc 11 74 81 e0            	vmovups	%ymm6, -0x20(%rcx,%rax,4)
     537: c5 fc 11 3c 81               	vmovups	%ymm7, (%rcx,%rax,4)
     53c: 48 83 c0 10                  	addq	$0x10, %rax
     540: 49 39 c6                     	cmpq	%rax, %r14
     543: 75 ab                        	jne	0x4f0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x3d0>
     545: 48 8b 45 c0                  	movq	-0x40(%rbp), %rax
     549: 4c 39 f0                     	cmpq	%r14, %rax
     54c: 4c 8b 7d b0                  	movq	-0x50(%rbp), %r15
     550: 0f 84 0a fe ff ff            	je	0x360 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x240>
     556: a8 0c                        	testb	$0xc, %al
     558: 0f 84 e3 00 00 00            	je	0x641 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x521>
     55e: 49 89 c0                     	movq	%rax, %r8
     561: 49 83 e0 fc                  	andq	$-0x4, %r8
     565: 4b 8d 0c 02                  	leaq	(%r10,%r8), %rcx
     569: c4 e2 79 18 f2               	vbroadcastss	%xmm2, %xmm6
     56e: c4 e2 79 18 fb               	vbroadcastss	%xmm3, %xmm7
     573: c4 62 79 18 c4               	vbroadcastss	%xmm4, %xmm8
     578: c4 62 79 18 cd               	vbroadcastss	%xmm5, %xmm9
     57d: 4b 8d 04 91                  	leaq	(%r9,%r10,4), %rax
     581: 4b 8d 34 93                  	leaq	(%r11,%r10,4), %rsi
     585: 48 8b 7d d0                  	movq	-0x30(%rbp), %rdi
     589: 4a 8d 3c 97                  	leaq	(%rdi,%r10,4), %rdi
     58d: 4f 8d 3c 94                  	leaq	(%r12,%r10,4), %r15
     591: 4e 8d 14 95 00 00 00 00      	leaq	(,%r10,4), %r10
     599: 4d 01 ea                     	addq	%r13, %r10
     59c: 0f 1f 40 00                  	nopl	(%rax)
     5a0: c4 01 78 10 14 b7            	vmovups	(%r15,%r14,4), %xmm10
     5a6: c4 02 49 a8 14 b2            	vfmadd213ps	(%r10,%r14,4), %xmm6, %xmm10 ## xmm10 = (xmm6 * xmm10) + mem
     5ac: c4 22 41 b8 14 b7            	vfmadd231ps	(%rdi,%r14,4), %xmm7, %xmm10 ## xmm10 = (xmm7 * mem) + xmm10
     5b2: c4 22 39 b8 14 b6            	vfmadd231ps	(%rsi,%r14,4), %xmm8, %xmm10 ## xmm10 = (xmm8 * mem) + xmm10
     5b8: c4 22 31 b8 14 b0            	vfmadd231ps	(%rax,%r14,4), %xmm9, %xmm10 ## xmm10 = (xmm9 * mem) + xmm10
     5be: c4 01 78 11 14 b2            	vmovups	%xmm10, (%r10,%r14,4)
     5c4: 49 83 c6 04                  	addq	$0x4, %r14
     5c8: 4d 39 f0                     	cmpq	%r14, %r8
     5cb: 75 d3                        	jne	0x5a0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x480>
     5cd: 4c 39 45 c0                  	cmpq	%r8, -0x40(%rbp)
     5d1: 4c 8b 7d b0                  	movq	-0x50(%rbp), %r15
     5d5: 0f 84 85 fd ff ff            	je	0x360 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x240>
     5db: 48 89 d8                     	movq	%rbx, %rax
     5de: 48 29 c8                     	subq	%rcx, %rax
     5e1: 49 8d 34 89                  	leaq	(%r9,%rcx,4), %rsi
     5e5: 49 8d 3c 8b                  	leaq	(%r11,%rcx,4), %rdi
     5e9: 4c 8b 45 d0                  	movq	-0x30(%rbp), %r8
     5ed: 4d 8d 04 88                  	leaq	(%r8,%rcx,4), %r8
     5f1: 4d 8d 14 8c                  	leaq	(%r12,%rcx,4), %r10
     5f5: 48 8d 0c 8d 00 00 00 00      	leaq	(,%rcx,4), %rcx
     5fd: 4c 01 e9                     	addq	%r13, %rcx
     600: 45 31 f6                     	xorl	%r14d, %r14d
     603: 66 66 66 66 2e 0f 1f 84 00 00 00 00 00       	nopw	%cs:(%rax,%rax)
     610: c4 81 7a 10 34 b2            	vmovss	(%r10,%r14,4), %xmm6
     616: c4 a2 69 a9 34 b1            	vfmadd213ss	(%rcx,%r14,4), %xmm2, %xmm6 ## xmm6 = (xmm2 * xmm6) + mem
     61c: c4 82 61 b9 34 b0            	vfmadd231ss	(%r8,%r14,4), %xmm3, %xmm6 ## xmm6 = (xmm3 * mem) + xmm6
     622: c4 a2 59 b9 34 b7            	vfmadd231ss	(%rdi,%r14,4), %xmm4, %xmm6 ## xmm6 = (xmm4 * mem) + xmm6
     628: c4 a2 51 b9 34 b6            	vfmadd231ss	(%rsi,%r14,4), %xmm5, %xmm6 ## xmm6 = (xmm5 * mem) + xmm6
     62e: c4 a1 7a 11 34 b1            	vmovss	%xmm6, (%rcx,%r14,4)
     634: 49 ff c6                     	incq	%r14
     637: 4c 39 f0                     	cmpq	%r14, %rax
     63a: 75 d4                        	jne	0x610 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x4f0>
     63c: e9 1f fd ff ff               	jmp	0x360 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x240>
     641: 4d 01 f2                     	addq	%r14, %r10
     644: e9 53 fe ff ff               	jmp	0x49c <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x37c>
     649: 0f 1f 80 00 00 00 00         	nopl	(%rax)
     650: 48 89 f8                     	movq	%rdi, %rax
     653: 49 0f af c0                  	imulq	%r8, %rax
     657: 48 8b 8d 68 ff ff ff         	movq	-0x98(%rbp), %rcx
     65e: 4c 8d 0c 01                  	leaq	(%rcx,%rax), %r9
     662: 48 03 45 c8                  	addq	-0x38(%rbp), %rax
     666: eb 2d                        	jmp	0x695 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x575>
     668: 0f 1f 84 00 00 00 00 00      	nopl	(%rax,%rax)
     670: 4c 8b 45 a8                  	movq	-0x58(%rbp), %r8
     674: 49 ff c0                     	incq	%r8
     677: 48 8b bd 78 ff ff ff         	movq	-0x88(%rbp), %rdi
     67e: 4c 8b 4d d0                  	movq	-0x30(%rbp), %r9
     682: 49 01 f9                     	addq	%rdi, %r9
     685: 48 01 f8                     	addq	%rdi, %rax
     688: 4c 8b 7d b0                  	movq	-0x50(%rbp), %r15
     68c: 4d 39 f8                     	cmpq	%r15, %r8
     68f: 0f 84 cb fb ff ff            	je	0x260 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x140>
     695: 4c 89 45 a8                  	movq	%r8, -0x58(%rbp)
     699: 48 8b 8d 70 ff ff ff         	movq	-0x90(%rbp), %rcx
     6a0: c4 a2 7d 18 14 81            	vbroadcastss	(%rcx,%r8,4), %ymm2
     6a6: b9 08 00 00 00               	movl	$0x8, %ecx
     6ab: 48 8b b5 30 ff ff ff         	movq	-0xd0(%rbp), %rsi
     6b2: 49 89 dc                     	movq	%rbx, %r12
     6b5: 4c 89 4d d0                  	movq	%r9, -0x30(%rbp)
     6b9: 4c 8b 7d 80                  	movq	-0x80(%rbp), %r15
     6bd: 31 ff                        	xorl	%edi, %edi
     6bf: 90                           	nop
     6c0: 49 89 ca                     	movq	%rcx, %r10
     6c3: 49 89 fe                     	movq	%rdi, %r14
     6c6: 49 89 f0                     	movq	%rsi, %r8
     6c9: c4 c1 7c 10 59 a0            	vmovups	-0x60(%r9), %ymm3
     6cf: c4 c2 6d a8 5f a0            	vfmadd213ps	-0x60(%r15), %ymm2, %ymm3 ## ymm3 = (ymm2 * ymm3) + mem
     6d5: c4 c1 7c 11 5f a0            	vmovups	%ymm3, -0x60(%r15)
     6db: 48 83 c1 08                  	addq	$0x8, %rcx
     6df: 48 83 c7 f8                  	addq	$-0x8, %rdi
     6e3: 49 83 c7 20                  	addq	$0x20, %r15
     6e7: 49 83 c1 20                  	addq	$0x20, %r9
     6eb: 49 83 c4 f8                  	addq	$-0x8, %r12
     6ef: 48 83 c6 f8                  	addq	$-0x8, %rsi
     6f3: 48 39 d9                     	cmpq	%rbx, %rcx
     6f6: 76 c8                        	jbe	0x6c0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x5a0>
     6f8: 49 89 fb                     	movq	%rdi, %r11
     6fb: 49 f7 db                     	negq	%r11
     6fe: 49 39 db                     	cmpq	%rbx, %r11
     701: 0f 83 69 ff ff ff            	jae	0x670 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x550>
     707: 48 8d 34 3b                  	leaq	(%rbx,%rdi), %rsi
     70b: 48 83 fe 03                  	cmpq	$0x3, %rsi
     70f: 0f 86 eb 00 00 00            	jbe	0x800 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x6e0>
     715: 48 83 fe 20                  	cmpq	$0x20, %rsi
     719: 73 07                        	jae	0x722 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x602>
     71b: 31 c9                        	xorl	%ecx, %ecx
     71d: e9 8b 00 00 00               	jmp	0x7ad <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x68d>
     722: 48 89 75 c0                  	movq	%rsi, -0x40(%rbp)
     726: 48 89 f1                     	movq	%rsi, %rcx
     729: 48 83 e1 e0                  	andq	$-0x20, %rcx
     72d: 49 83 e0 e0                  	andq	$-0x20, %r8
     731: 31 f6                        	xorl	%esi, %esi
     733: 66 66 66 66 2e 0f 1f 84 00 00 00 00 00       	nopw	%cs:(%rax,%rax)
     740: c4 c1 7c 10 5c b1 a0         	vmovups	-0x60(%r9,%rsi,4), %ymm3
     747: c4 c1 7c 10 64 b1 c0         	vmovups	-0x40(%r9,%rsi,4), %ymm4
     74e: c4 c1 7c 10 6c b1 e0         	vmovups	-0x20(%r9,%rsi,4), %ymm5
     755: c4 c1 7c 10 34 b1            	vmovups	(%r9,%rsi,4), %ymm6
     75b: c4 c2 6d a8 5c b7 a0         	vfmadd213ps	-0x60(%r15,%rsi,4), %ymm2, %ymm3 ## ymm3 = (ymm2 * ymm3) + mem
     762: c4 c2 6d a8 64 b7 c0         	vfmadd213ps	-0x40(%r15,%rsi,4), %ymm2, %ymm4 ## ymm4 = (ymm2 * ymm4) + mem
     769: c4 c2 6d a8 6c b7 e0         	vfmadd213ps	-0x20(%r15,%rsi,4), %ymm2, %ymm5 ## ymm5 = (ymm2 * ymm5) + mem
     770: c4 c2 6d a8 34 b7            	vfmadd213ps	(%r15,%rsi,4), %ymm2, %ymm6 ## ymm6 = (ymm2 * ymm6) + mem
     776: c4 c1 7c 11 5c b7 a0         	vmovups	%ymm3, -0x60(%r15,%rsi,4)
     77d: c4 c1 7c 11 64 b7 c0         	vmovups	%ymm4, -0x40(%r15,%rsi,4)
     784: c4 c1 7c 11 6c b7 e0         	vmovups	%ymm5, -0x20(%r15,%rsi,4)
     78b: c4 c1 7c 11 34 b7            	vmovups	%ymm6, (%r15,%rsi,4)
     791: 48 83 c6 20                  	addq	$0x20, %rsi
     795: 49 39 f0                     	cmpq	%rsi, %r8
     798: 75 a6                        	jne	0x740 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x620>
     79a: 48 8b 75 c0                  	movq	-0x40(%rbp), %rsi
     79e: 48 39 ce                     	cmpq	%rcx, %rsi
     7a1: 0f 84 c9 fe ff ff            	je	0x670 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x550>
     7a7: 40 f6 c6 1c                  	testb	$0x1c, %sil
     7ab: 74 74                        	je	0x821 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x701>
     7ad: 48 2b 75 88                  	subq	-0x78(%rbp), %rsi
     7b1: 49 01 f3                     	addq	%rsi, %r11
     7b4: c4 e2 79 18 da               	vbroadcastss	%xmm2, %xmm3
     7b9: 49 01 ca                     	addq	%rcx, %r10
     7bc: 4c 29 f1                     	subq	%r14, %rcx
     7bf: 48 8b b5 38 ff ff ff         	movq	-0xc8(%rbp), %rsi
     7c6: 66 2e 0f 1f 84 00 00 00 00 00	nopw	%cs:(%rax,%rax)
     7d0: c4 a1 78 10 24 90            	vmovups	(%rax,%r10,4), %xmm4
     7d6: c4 82 61 a8 64 95 00         	vfmadd213ps	(%r13,%r10,4), %xmm3, %xmm4 ## xmm4 = (xmm3 * xmm4) + mem
     7dd: c4 81 78 11 64 95 00         	vmovups	%xmm4, (%r13,%r10,4)
     7e4: 49 83 c2 04                  	addq	$0x4, %r10
     7e8: 48 83 c1 04                  	addq	$0x4, %rcx
     7ec: 48 39 ce                     	cmpq	%rcx, %rsi
     7ef: 75 df                        	jne	0x7d0 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x6b0>
     7f1: 48 83 7d 88 00               	cmpq	$0x0, -0x78(%rbp)
     7f6: 0f 84 74 fe ff ff            	je	0x670 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x550>
     7fc: 0f 1f 40 00                  	nopl	(%rax)
     800: c4 a1 7a 10 1c 98            	vmovss	(%rax,%r11,4), %xmm3
     806: c4 82 69 a9 5c 9d 00         	vfmadd213ss	(%r13,%r11,4), %xmm2, %xmm3 ## xmm3 = (xmm2 * xmm3) + mem
     80d: c4 81 7a 11 5c 9d 00         	vmovss	%xmm3, (%r13,%r11,4)
     814: 49 ff c3                     	incq	%r11
     817: 4c 39 db                     	cmpq	%r11, %rbx
     81a: 75 e4                        	jne	0x800 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x6e0>
     81c: e9 4f fe ff ff               	jmp	0x670 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x550>
     821: 49 83 e4 e0                  	andq	$-0x20, %r12
     825: 49 29 fc                     	subq	%rdi, %r12
     828: 4d 89 e3                     	movq	%r12, %r11
     82b: eb d3                        	jmp	0x800 <__ZN4lab215matmul_simd_dynEPKfS1_Pfmmm+0x6e0>
     82d: 48 81 c4 b8 00 00 00         	addq	$0xb8, %rsp
     834: 5b                           	popq	%rbx
     835: 41 5c                        	popq	%r12
     837: 41 5d                        	popq	%r13
     839: 41 5e                        	popq	%r14
     83b: 41 5f                        	popq	%r15
     83d: 5d                           	popq	%rbp
     83e: c5 f8 77                     	vzeroupper
     841: c3                           	retq
     842: 66 66 66 66 66 2e 0f 1f 84 00 00 00 00 00    	nopw	%cs:(%rax,%rax)

0000000000000850 <__ZN4lab219active_simd_backendEv>:
     850: 55                           	pushq	%rbp
     851: 48 89 e5                     	movq	%rsp, %rbp
     854: 48 8d 05 65 00 00 00         	leaq	0x65(%rip), %rax        ## 0x8c0 <__ZN4lab219active_simd_backendEv+0x70>
     85b: 5d                           	popq	%rbp
     85c: c3                           	retq
