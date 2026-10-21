	.file	"predict.c"
	.text
	.p2align 4
	.type	main._omp_fn.1, @function
main._omp_fn.1:
.LFB42:
	.cfi_startproc
	endbr64
	pushq	%rbp
	.cfi_def_cfa_offset 16
	.cfi_offset 6, -16
	movq	%rsp, %rbp
	.cfi_def_cfa_register 6
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	.cfi_offset 13, -24
	.cfi_offset 12, -32
	.cfi_offset 3, -40
	movq	(%rdi), %r13
	andq	$-64, %rsp
	testq	%r13, %r13
	je	.L30
	movq	%rdi, %r12
	call	omp_get_num_threads@PLT
	movl	%eax, %ebx
	call	omp_get_thread_num@PLT
	movslq	%ebx, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%r13, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L3
.L16:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rsi
	cmpq	%rsi, %rdx
	jnb	.L30
	leaq	-1(%rax), %rcx
	movq	16(%r12), %r8
	movq	8(%r12), %rdi
	cmpq	$30, %rcx
	jbe	.L14
	leaq	(%r8,%rdx), %r11
	leaq	(%rdi,%rsi,2), %r9
	leaq	(%rdi,%rdx,2), %r10
	cmpq	%r9, %r11
	jnb	.L18
	leaq	(%r8,%rsi), %r9
	cmpq	%r9, %r10
	jnb	.L18
	.p2align 4,,10
	.p2align 3
.L14:
	movzwl	(%rdi,%rdx,2), %ecx
	movl	%ecx, %eax
	shrw	$7, %ax
	xorl	%ecx, %eax
	andl	$127, %ecx
	andl	$127, %eax
	sarl	%ecx
	xorl	%ecx, %eax
	notl	%eax
	andl	$1, %eax
	movb	%al, (%r8,%rdx)
	incq	%rdx
	cmpq	%rdx, %rsi
	jne	.L14
.L30:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L3:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L16
	.p2align 4,,10
	.p2align 3
.L18:
	cmpq	$62, %rcx
	jbe	.L17
	movl	$127, %r9d
	movq	%rax, %rbx
	xorl	%ecx, %ecx
	vpbroadcastb	%r9d, %zmm3
	movl	$1, %r9d
	andq	$-64, %rbx
	vpbroadcastb	%r9d, %zmm4
	.p2align 4,,10
	.p2align 3
.L8:
	vmovdqu16	(%r10,%rcx,2), %zmm5
	vmovdqu16	64(%r10,%rcx,2), %zmm6
	vpmovwb	%zmm5, %ymm0
	vpsrlw	$7, %zmm6, %zmm2
	vpmovwb	%zmm6, %ymm1
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	vpsrlw	$7, %zmm5, %zmm1
	vpmovwb	%zmm2, %ymm2
	vpmovwb	%zmm1, %ymm1
	vinserti64x4	$0x1, %ymm2, %zmm1, %zmm1
	vmovdqa64	%zmm3, %zmm2
	vpternlogd	$96, %zmm1, %zmm0, %zmm2
	vpandq	%zmm3, %zmm0, %zmm0
	vpsrlw	$1, %zmm0, %zmm0
	vpternlogd	$120, %zmm3, %zmm0, %zmm2
	vpandnq	%zmm4, %zmm2, %zmm0
	vmovdqu8	%zmm0, (%r11,%rcx)
	addq	$64, %rcx
	cmpq	%rcx, %rbx
	jne	.L8
	addq	%rbx, %rdx
	movq	%rdx, %rcx
	cmpq	%rbx, %rax
	je	.L29
	subq	%rbx, %rax
	leaq	-1(%rax), %r9
	cmpq	$30, %r9
	jbe	.L13
.L7:
	leaq	(%rdi,%rdx,2), %r9
	vmovdqu16	(%r9), %ymm1
	vmovdqu16	32(%r9), %ymm3
	movl	$255, %r9d
	vpbroadcastw	%r9d, %ymm2
	movl	$127, %r9d
	vpand	%ymm1, %ymm2, %ymm0
	vpsrlw	$7, %ymm1, %ymm1
	vpand	%ymm3, %ymm2, %ymm4
	vpsrlw	$7, %ymm3, %ymm3
	vpand	%ymm1, %ymm2, %ymm1
	vpackuswb	%ymm4, %ymm0, %ymm0
	vpand	%ymm3, %ymm2, %ymm2
	vpbroadcastb	%r9d, %ymm3
	vpermq	$216, %ymm0, %ymm0
	movl	$1, %r9d
	vpackuswb	%ymm2, %ymm1, %ymm1
	vmovdqa	%ymm3, %ymm2
	vpermq	$216, %ymm1, %ymm1
	vpternlogd	$96, %ymm1, %ymm0, %ymm2
	vpand	%ymm0, %ymm3, %ymm0
	vpsrlw	$1, %ymm0, %ymm0
	vmovdqa	%ymm2, %ymm1
	vpternlogd	$120, %ymm3, %ymm0, %ymm1
	vpbroadcastb	%r9d, %ymm0
	vpandn	%ymm0, %ymm1, %ymm0
	vmovdqu8	%ymm0, (%r8,%rdx)
	movq	%rax, %rdx
	andq	$-32, %rdx
	addq	%rdx, %rcx
	testb	$31, %al
	je	.L29
	.p2align 4,,10
	.p2align 3
.L13:
	movzwl	(%rdi,%rcx,2), %edx
	movl	%edx, %eax
	shrw	$7, %ax
	xorl	%edx, %eax
	andl	$127, %edx
	andl	$127, %eax
	sarl	%edx
	xorl	%edx, %eax
	notl	%eax
	andl	$1, %eax
	movb	%al, (%r8,%rcx)
	incq	%rcx
	cmpq	%rsi, %rcx
	jb	.L13
.L29:
	vzeroupper
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
.L17:
	.cfi_restore_state
	movq	%rdx, %rcx
	jmp	.L7
	.cfi_endproc
.LFE42:
	.size	main._omp_fn.1, .-main._omp_fn.1
	.p2align 4
	.type	main._omp_fn.0, @function
main._omp_fn.0:
.LFB41:
	.cfi_startproc
	endbr64
	pushq	%rbp
	.cfi_def_cfa_offset 16
	.cfi_offset 6, -16
	movq	%rsp, %rbp
	.cfi_def_cfa_register 6
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	.cfi_offset 13, -24
	.cfi_offset 12, -32
	.cfi_offset 3, -40
	movq	(%rdi), %r12
	andq	$-64, %rsp
	testq	%r12, %r12
	je	.L62
	movq	%rdi, %r13
	call	omp_get_num_threads@PLT
	movl	%eax, %ebx
	call	omp_get_thread_num@PLT
	movslq	%ebx, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%r12, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L35
.L48:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rdi
	cmpq	%rdi, %rdx
	jnb	.L62
	leaq	-1(%rax), %rsi
	movq	16(%r13), %r9
	movq	8(%r13), %r8
	cmpq	$30, %rsi
	jbe	.L46
	leaq	(%r9,%rdx), %r10
	leaq	(%r8,%rdi,2), %r11
	leaq	(%r8,%rdx,2), %rcx
	cmpq	%r11, %r10
	jnb	.L50
	leaq	(%r9,%rdi), %r11
	cmpq	%r11, %rcx
	jnb	.L50
	.p2align 4,,10
	.p2align 3
.L46:
	movzwl	(%r8,%rdx,2), %eax
	movb	%al, (%r9,%rdx)
	incq	%rdx
	cmpq	%rdx, %rdi
	jne	.L46
.L62:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L35:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L48
	.p2align 4,,10
	.p2align 3
.L50:
	cmpq	$62, %rsi
	jbe	.L49
	movq	%rax, %r11
	xorl	%esi, %esi
	andq	$-64, %r11
	.p2align 4,,10
	.p2align 3
.L40:
	vmovdqu16	(%rcx,%rsi,2), %zmm2
	vmovdqu16	64(%rcx,%rsi,2), %zmm3
	vpmovwb	%zmm2, %ymm0
	vpmovwb	%zmm3, %ymm1
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	vmovdqu8	%zmm0, (%r10,%rsi)
	addq	$64, %rsi
	cmpq	%r11, %rsi
	jne	.L40
	addq	%rsi, %rdx
	movq	%rdx, %rcx
	cmpq	%rsi, %rax
	je	.L61
	subq	%rsi, %rax
	leaq	-1(%rax), %rsi
	cmpq	$30, %rsi
	jbe	.L45
.L39:
	movl	$255, %esi
	leaq	(%r8,%rdx,2), %r10
	vpbroadcastw	%esi, %ymm0
	vpand	(%r10), %ymm0, %ymm1
	vpand	32(%r10), %ymm0, %ymm0
	vpackuswb	%ymm0, %ymm1, %ymm0
	vpermq	$216, %ymm0, %ymm0
	vmovdqu8	%ymm0, (%r9,%rdx)
	movq	%rax, %rdx
	andq	$-32, %rdx
	addq	%rdx, %rcx
	testb	$31, %al
	je	.L61
	.p2align 4,,10
	.p2align 3
.L45:
	movzwl	(%r8,%rcx,2), %eax
	movb	%al, (%r9,%rcx)
	incq	%rcx
	cmpq	%rdi, %rcx
	jb	.L45
.L61:
	vzeroupper
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
.L49:
	.cfi_restore_state
	movq	%rdx, %rcx
	jmp	.L39
	.cfi_endproc
.LFE41:
	.size	main._omp_fn.0, .-main._omp_fn.0
	.p2align 4
	.type	main._omp_fn.3, @function
main._omp_fn.3:
.LFB44:
	.cfi_startproc
	endbr64
	pushq	%rbp
	.cfi_def_cfa_offset 16
	.cfi_offset 6, -16
	movq	%rsp, %rbp
	.cfi_def_cfa_register 6
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	.cfi_offset 13, -24
	.cfi_offset 12, -32
	.cfi_offset 3, -40
	movq	(%rdi), %r13
	andq	$-64, %rsp
	testq	%r13, %r13
	je	.L93
	movq	%rdi, %r12
	call	omp_get_num_threads@PLT
	movl	%eax, %ebx
	call	omp_get_thread_num@PLT
	movslq	%ebx, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%r13, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L66
.L79:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rcx
	cmpq	%rcx, %rdx
	jnb	.L93
	leaq	-1(%rax), %r8
	movq	16(%r12), %rdi
	movq	8(%r12), %rsi
	cmpq	$30, %r8
	jbe	.L77
	leaq	(%rdi,%rdx), %r11
	leaq	(%rsi,%rcx,2), %r10
	leaq	(%rsi,%rdx,2), %r9
	cmpq	%r10, %r11
	jnb	.L81
	leaq	(%rdi,%rcx), %r10
	cmpq	%r10, %r9
	jnb	.L81
	.p2align 4,,10
	.p2align 3
.L77:
	movzwl	(%rsi,%rdx,2), %r8d
	movl	%r8d, %eax
	andl	$127, %r8d
	shrw	$7, %ax
	andl	$127, %eax
	imull	%r8d, %eax
	imull	$-1227133513, %eax, %eax
	subl	$613566757, %eax
	cmpl	$613566756, %eax
	setbe	(%rdi,%rdx)
	incq	%rdx
	cmpq	%rdx, %rcx
	jne	.L77
.L93:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L66:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L79
	.p2align 4,,10
	.p2align 3
.L81:
	cmpq	$62, %r8
	jbe	.L80
	movl	$127, %ebx
	movq	%rax, %r10
	vmovdqa32	.LC7(%rip), %zmm8
	vmovdqa64	.LC10(%rip), %zmm9
	vpbroadcastw	%ebx, %zmm7
	movl	$-1840700269, %ebx
	andq	$-64, %r10
	xorl	%r8d, %r8d
	vpbroadcastd	%ebx, %zmm4
	movl	$3, %ebx
	vpbroadcastd	%ebx, %zmm6
	movl	$1, %ebx
	vpbroadcastd	%ebx, %zmm5
	.p2align 4,,10
	.p2align 3
.L71:
	vpsrlw	$7, (%r9,%r8,2), %zmm1
	vpandq	(%r9,%r8,2), %zmm7, %zmm0
	vpandq	64(%r9,%r8,2), %zmm7, %zmm2
	vpandq	%zmm7, %zmm1, %zmm1
	vpmullw	%zmm0, %zmm1, %zmm1
	vpsrlw	$7, 64(%r9,%r8,2), %zmm0
	vpandq	%zmm7, %zmm0, %zmm0
	vpmullw	%zmm2, %zmm0, %zmm0
	vpmovzxwd	%ymm1, %zmm10
	vextracti64x4	$0x1, %zmm1, %ymm1
	vpmovzxwd	%ymm1, %zmm1
	vpsrlq	$32, %zmm1, %zmm11
	vpmuldq	%zmm4, %zmm1, %zmm3
	vpmuldq	%zmm4, %zmm11, %zmm11
	vpmovzxwd	%ymm0, %zmm2
	vextracti64x4	$0x1, %zmm0, %ymm0
	vpmovzxwd	%ymm0, %zmm0
	vpermt2d	%zmm11, %zmm8, %zmm3
	vpaddd	%zmm1, %zmm3, %zmm3
	vpsrad	$2, %zmm3, %zmm3
	vpslld	$3, %zmm3, %zmm11
	vpsubd	%zmm3, %zmm11, %zmm3
	vpsrlq	$32, %zmm2, %zmm11
	vpsubd	%zmm3, %zmm1, %zmm1
	vpmuldq	%zmm4, %zmm11, %zmm11
	vpmuldq	%zmm4, %zmm2, %zmm3
	vpermt2d	%zmm11, %zmm8, %zmm3
	vpaddd	%zmm2, %zmm3, %zmm3
	vpsrad	$2, %zmm3, %zmm3
	vpslld	$3, %zmm3, %zmm11
	vpsubd	%zmm3, %zmm11, %zmm3
	vpsrlq	$32, %zmm0, %zmm11
	vpsubd	%zmm3, %zmm2, %zmm2
	vpmuldq	%zmm4, %zmm11, %zmm11
	vpmuldq	%zmm4, %zmm0, %zmm3
	vpermt2d	%zmm11, %zmm8, %zmm3
	vpaddd	%zmm0, %zmm3, %zmm3
	vpsrad	$2, %zmm3, %zmm3
	vpslld	$3, %zmm3, %zmm11
	vpsubd	%zmm3, %zmm11, %zmm3
	vpsubd	%zmm3, %zmm0, %zmm11
	vpsrlq	$32, %zmm10, %zmm0
	vpmuldq	%zmm4, %zmm10, %zmm3
	vpmuldq	%zmm4, %zmm0, %zmm0
	vpermt2d	%zmm0, %zmm8, %zmm3
	vpaddd	%zmm10, %zmm3, %zmm3
	vpsrad	$2, %zmm3, %zmm3
	vpslld	$3, %zmm3, %zmm0
	vpsubd	%zmm3, %zmm0, %zmm0
	vpsubd	%zmm0, %zmm10, %zmm10
	vpcmpd	$0, %zmm6, %zmm10, %k1
	vmovdqa32	%zmm5, %zmm0{%k1}{z}
	vpcmpd	$0, %zmm6, %zmm1, %k1
	vmovdqa32	%zmm5, %zmm3{%k1}{z}
	vpcmpd	$0, %zmm6, %zmm2, %k1
	vpermt2w	%zmm3, %zmm9, %zmm0
	vpmovwb	%zmm0, %ymm0
	vmovdqa32	%zmm5, %zmm1{%k1}{z}
	vpcmpd	$0, %zmm6, %zmm11, %k1
	vmovdqa32	%zmm5, %zmm2{%k1}{z}
	vpermt2w	%zmm2, %zmm9, %zmm1
	vpmovwb	%zmm1, %ymm1
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	vmovdqu8	%zmm0, (%r11,%r8)
	addq	$64, %r8
	cmpq	%r8, %r10
	jne	.L71
	addq	%r10, %rdx
	movq	%rdx, %r8
	cmpq	%r10, %rax
	je	.L92
	subq	%r10, %rax
	leaq	-1(%rax), %r9
	cmpq	$30, %r9
	jbe	.L76
.L70:
	leaq	(%rsi,%rdx,2), %r9
	vmovdqa	.LC13(%rip), %ymm4
	vmovdqu16	(%r9), %ymm1
	vmovdqu16	32(%r9), %ymm3
	movl	$127, %r9d
	vpbroadcastw	%r9d, %ymm0
	movl	$-1840700269, %r9d
	vpsrlw	$7, %ymm1, %ymm2
	vpand	%ymm0, %ymm1, %ymm1
	vpbroadcastd	%r9d, %ymm5
	movl	$3, %r9d
	vpand	%ymm0, %ymm2, %ymm2
	vpmullw	%ymm1, %ymm2, %ymm2
	vpsrlw	$7, %ymm3, %ymm1
	vpand	%ymm0, %ymm3, %ymm3
	vpand	%ymm0, %ymm1, %ymm1
	vpmullw	%ymm3, %ymm1, %ymm1
	vpmovzxwd	%xmm2, %ymm0
	vextracti128	$0x1, %ymm2, %xmm2
	vpmovzxwd	%xmm2, %ymm2
	vpsrlq	$32, %ymm2, %ymm7
	vpmuldq	%ymm5, %ymm2, %ymm6
	vpmovzxwd	%xmm1, %ymm3
	vpmuldq	%ymm5, %ymm7, %ymm7
	vextracti128	$0x1, %ymm1, %xmm1
	vpmovzxwd	%xmm1, %ymm1
	vpermt2d	%ymm7, %ymm4, %ymm6
	vpaddd	%ymm2, %ymm6, %ymm6
	vpsrad	$2, %ymm6, %ymm6
	vpslld	$3, %ymm6, %ymm7
	vpsubd	%ymm6, %ymm7, %ymm6
	vpsrlq	$32, %ymm3, %ymm7
	vpmuldq	%ymm5, %ymm7, %ymm7
	vpsubd	%ymm6, %ymm2, %ymm2
	vpmuldq	%ymm5, %ymm3, %ymm6
	vpermt2d	%ymm7, %ymm4, %ymm6
	vpaddd	%ymm3, %ymm6, %ymm6
	vpsrad	$2, %ymm6, %ymm6
	vpslld	$3, %ymm6, %ymm7
	vpsubd	%ymm6, %ymm7, %ymm6
	vpsrlq	$32, %ymm1, %ymm7
	vpmuldq	%ymm5, %ymm7, %ymm7
	vpsubd	%ymm6, %ymm3, %ymm3
	vpmuldq	%ymm5, %ymm1, %ymm6
	vpermt2d	%ymm7, %ymm4, %ymm6
	vpaddd	%ymm1, %ymm6, %ymm6
	vpsrad	$2, %ymm6, %ymm6
	vpslld	$3, %ymm6, %ymm7
	vpsubd	%ymm6, %ymm7, %ymm6
	vpmuldq	%ymm5, %ymm0, %ymm7
	vpsubd	%ymm6, %ymm1, %ymm1
	vpsrlq	$32, %ymm0, %ymm6
	vpmuldq	%ymm5, %ymm6, %ymm5
	vpermi2d	%ymm5, %ymm7, %ymm4
	vpaddd	%ymm0, %ymm4, %ymm4
	vpsrad	$2, %ymm4, %ymm4
	vpslld	$3, %ymm4, %ymm5
	vpsubd	%ymm4, %ymm5, %ymm4
	vpbroadcastd	%r9d, %ymm5
	movl	$1, %r9d
	vpcmpeqd	%ymm5, %ymm2, %ymm2
	vpcmpeqd	%ymm5, %ymm3, %ymm3
	vpsubd	%ymm4, %ymm0, %ymm0
	vpcmpeqd	%ymm5, %ymm0, %ymm0
	vpcmpeqd	%ymm5, %ymm1, %ymm1
	vpbroadcastd	%r9d, %ymm4
	movl	$255, %r9d
	vpand	%ymm4, %ymm2, %ymm2
	vpand	%ymm4, %ymm3, %ymm3
	vpand	%ymm4, %ymm1, %ymm1
	vpand	%ymm4, %ymm0, %ymm0
	vmovdqa	.LC16(%rip), %ymm4
	vpermt2w	%ymm2, %ymm4, %ymm0
	vpermi2w	%ymm1, %ymm3, %ymm4
	vpbroadcastw	%r9d, %ymm1
	vpand	%ymm0, %ymm1, %ymm0
	vpand	%ymm4, %ymm1, %ymm1
	vpackuswb	%ymm1, %ymm0, %ymm0
	vpermq	$216, %ymm0, %ymm0
	vmovdqu8	%ymm0, (%rdi,%rdx)
	movq	%rax, %rdx
	andq	$-32, %rdx
	addq	%rdx, %r8
	testb	$31, %al
	je	.L92
	.p2align 4,,10
	.p2align 3
.L76:
	movzwl	(%rsi,%r8,2), %edx
	movl	%edx, %eax
	andl	$127, %edx
	shrw	$7, %ax
	andl	$127, %eax
	imull	%edx, %eax
	imull	$-1227133513, %eax, %eax
	subl	$613566757, %eax
	cmpl	$613566756, %eax
	setbe	(%rdi,%r8)
	incq	%r8
	cmpq	%rcx, %r8
	jb	.L76
.L92:
	vzeroupper
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
.L80:
	.cfi_restore_state
	movq	%rdx, %r8
	jmp	.L70
	.cfi_endproc
.LFE44:
	.size	main._omp_fn.3, .-main._omp_fn.3
	.p2align 4
	.type	main._omp_fn.2, @function
main._omp_fn.2:
.LFB43:
	.cfi_startproc
	endbr64
	pushq	%rbp
	.cfi_def_cfa_offset 16
	.cfi_offset 6, -16
	movq	%rsp, %rbp
	.cfi_def_cfa_register 6
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	.cfi_offset 13, -24
	.cfi_offset 12, -32
	.cfi_offset 3, -40
	movq	(%rdi), %r12
	andq	$-64, %rsp
	testq	%r12, %r12
	je	.L124
	movq	%rdi, %r13
	call	omp_get_num_threads@PLT
	movl	%eax, %ebx
	call	omp_get_thread_num@PLT
	movslq	%ebx, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%r12, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L97
.L110:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rdi
	cmpq	%rdi, %rdx
	jnb	.L124
	leaq	-1(%rax), %rsi
	movq	16(%r13), %r9
	movq	8(%r13), %r8
	cmpq	$30, %rsi
	jbe	.L108
	leaq	(%r9,%rdx), %r10
	leaq	(%r8,%rdi,2), %r11
	leaq	(%r8,%rdx,2), %rcx
	cmpq	%r11, %r10
	jnb	.L112
	leaq	(%r9,%rdi), %r11
	cmpq	%r11, %rcx
	jnb	.L112
	.p2align 4,,10
	.p2align 3
.L108:
	movzwl	(%r8,%rdx,2), %eax
	movb	%al, (%r9,%rdx)
	incq	%rdx
	cmpq	%rdx, %rdi
	jne	.L108
.L124:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L97:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L110
	.p2align 4,,10
	.p2align 3
.L112:
	cmpq	$62, %rsi
	jbe	.L111
	movq	%rax, %r11
	xorl	%esi, %esi
	andq	$-64, %r11
	.p2align 4,,10
	.p2align 3
.L102:
	vmovdqu16	(%rcx,%rsi,2), %zmm2
	vmovdqu16	64(%rcx,%rsi,2), %zmm3
	vpmovwb	%zmm2, %ymm0
	vpmovwb	%zmm3, %ymm1
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	vmovdqu8	%zmm0, (%r10,%rsi)
	addq	$64, %rsi
	cmpq	%r11, %rsi
	jne	.L102
	addq	%rsi, %rdx
	movq	%rdx, %rcx
	cmpq	%rsi, %rax
	je	.L123
	subq	%rsi, %rax
	leaq	-1(%rax), %rsi
	cmpq	$30, %rsi
	jbe	.L107
.L101:
	movl	$255, %esi
	leaq	(%r8,%rdx,2), %r10
	vpbroadcastw	%esi, %ymm0
	vpand	(%r10), %ymm0, %ymm1
	vpand	32(%r10), %ymm0, %ymm0
	vpackuswb	%ymm0, %ymm1, %ymm0
	vpermq	$216, %ymm0, %ymm0
	vmovdqu8	%ymm0, (%r9,%rdx)
	movq	%rax, %rdx
	andq	$-32, %rdx
	addq	%rdx, %rcx
	testb	$31, %al
	je	.L123
	.p2align 4,,10
	.p2align 3
.L107:
	movzwl	(%r8,%rcx,2), %eax
	movb	%al, (%r9,%rcx)
	incq	%rcx
	cmpq	%rdi, %rcx
	jb	.L107
.L123:
	vzeroupper
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
.L111:
	.cfi_restore_state
	movq	%rdx, %rcx
	jmp	.L101
	.cfi_endproc
.LFE43:
	.size	main._omp_fn.2, .-main._omp_fn.2
	.p2align 4
	.type	main._omp_fn.5, @function
main._omp_fn.5:
.LFB46:
	.cfi_startproc
	endbr64
	pushq	%r12
	.cfi_def_cfa_offset 16
	.cfi_offset 12, -16
	pushq	%rbp
	.cfi_def_cfa_offset 24
	.cfi_offset 6, -24
	pushq	%rbx
	.cfi_def_cfa_offset 32
	.cfi_offset 3, -32
	movq	(%rdi), %rbx
	testq	%rbx, %rbx
	je	.L133
	movq	%rdi, %r12
	call	omp_get_num_threads@PLT
	movl	%eax, %ebp
	call	omp_get_thread_num@PLT
	movslq	%ebp, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%rbx, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L128
.L131:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	addq	%rdx, %rax
	cmpq	%rax, %rdx
	jnb	.L133
	movq	16(%r12), %r8
	movq	8(%r12), %rdi
	leaq	T(%rip), %rsi
	.p2align 4,,10
	.p2align 3
.L130:
	movzwl	(%rdi,%rdx,2), %ecx
	andl	$127, %ecx
	movzbl	(%rsi,%rcx), %ecx
	notl	%ecx
	andl	$1, %ecx
	movb	%cl, (%r8,%rdx)
	incq	%rdx
	cmpq	%rdx, %rax
	jne	.L130
.L133:
	popq	%rbx
	.cfi_remember_state
	.cfi_def_cfa_offset 24
	popq	%rbp
	.cfi_def_cfa_offset 16
	popq	%r12
	.cfi_def_cfa_offset 8
	ret
	.p2align 4,,10
	.p2align 3
.L128:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L131
	.cfi_endproc
.LFE46:
	.size	main._omp_fn.5, .-main._omp_fn.5
	.p2align 4
	.type	main._omp_fn.4, @function
main._omp_fn.4:
.LFB45:
	.cfi_startproc
	endbr64
	pushq	%rbp
	.cfi_def_cfa_offset 16
	.cfi_offset 6, -16
	movq	%rsp, %rbp
	.cfi_def_cfa_register 6
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	.cfi_offset 13, -24
	.cfi_offset 12, -32
	.cfi_offset 3, -40
	movq	(%rdi), %r12
	andq	$-64, %rsp
	testq	%r12, %r12
	je	.L164
	movq	%rdi, %r13
	call	omp_get_num_threads@PLT
	movl	%eax, %ebx
	call	omp_get_thread_num@PLT
	movslq	%ebx, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%r12, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L137
.L150:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rdi
	cmpq	%rdi, %rdx
	jnb	.L164
	leaq	-1(%rax), %rsi
	movq	16(%r13), %r9
	movq	8(%r13), %r8
	cmpq	$30, %rsi
	jbe	.L148
	leaq	(%r9,%rdx), %r10
	leaq	(%r8,%rdi,2), %r11
	leaq	(%r8,%rdx,2), %rcx
	cmpq	%r11, %r10
	jnb	.L152
	leaq	(%r9,%rdi), %r11
	cmpq	%r11, %rcx
	jnb	.L152
	.p2align 4,,10
	.p2align 3
.L148:
	movzwl	(%r8,%rdx,2), %eax
	movb	%al, (%r9,%rdx)
	incq	%rdx
	cmpq	%rdx, %rdi
	jne	.L148
.L164:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L137:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L150
	.p2align 4,,10
	.p2align 3
.L152:
	cmpq	$62, %rsi
	jbe	.L151
	movq	%rax, %r11
	xorl	%esi, %esi
	andq	$-64, %r11
	.p2align 4,,10
	.p2align 3
.L142:
	vmovdqu16	(%rcx,%rsi,2), %zmm2
	vmovdqu16	64(%rcx,%rsi,2), %zmm3
	vpmovwb	%zmm2, %ymm0
	vpmovwb	%zmm3, %ymm1
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	vmovdqu8	%zmm0, (%r10,%rsi)
	addq	$64, %rsi
	cmpq	%r11, %rsi
	jne	.L142
	addq	%rsi, %rdx
	movq	%rdx, %rcx
	cmpq	%rsi, %rax
	je	.L163
	subq	%rsi, %rax
	leaq	-1(%rax), %rsi
	cmpq	$30, %rsi
	jbe	.L147
.L141:
	movl	$255, %esi
	leaq	(%r8,%rdx,2), %r10
	vpbroadcastw	%esi, %ymm0
	vpand	(%r10), %ymm0, %ymm1
	vpand	32(%r10), %ymm0, %ymm0
	vpackuswb	%ymm0, %ymm1, %ymm0
	vpermq	$216, %ymm0, %ymm0
	vmovdqu8	%ymm0, (%r9,%rdx)
	movq	%rax, %rdx
	andq	$-32, %rdx
	addq	%rdx, %rcx
	testb	$31, %al
	je	.L163
	.p2align 4,,10
	.p2align 3
.L147:
	movzwl	(%r8,%rcx,2), %eax
	movb	%al, (%r9,%rcx)
	incq	%rcx
	cmpq	%rdi, %rcx
	jb	.L147
.L163:
	vzeroupper
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
.L151:
	.cfi_restore_state
	movq	%rdx, %rcx
	jmp	.L141
	.cfi_endproc
.LFE45:
	.size	main._omp_fn.4, .-main._omp_fn.4
	.p2align 4
	.type	main._omp_fn.7, @function
main._omp_fn.7:
.LFB48:
	.cfi_startproc
	endbr64
	pushq	%rbp
	.cfi_def_cfa_offset 16
	.cfi_offset 6, -16
	movq	%rsp, %rbp
	.cfi_def_cfa_register 6
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	.cfi_offset 13, -24
	.cfi_offset 12, -32
	.cfi_offset 3, -40
	movq	(%rdi), %r13
	andq	$-64, %rsp
	testq	%r13, %r13
	je	.L198
	movq	%rdi, %r12
	call	omp_get_num_threads@PLT
	movl	%eax, %ebx
	call	omp_get_thread_num@PLT
	movslq	%ebx, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%r13, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L168
.L186:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rsi
	cmpq	%rsi, %rdx
	jnb	.L198
	leaq	-1(%rax), %rcx
	movq	16(%r12), %r8
	movq	8(%r12), %rdi
	cmpq	$30, %rcx
	jbe	.L171
	leaq	(%r8,%rdx), %r11
	leaq	(%rdi,%rsi,2), %r10
	leaq	(%rdi,%rdx,2), %r9
	cmpq	%r10, %r11
	jnb	.L188
	leaq	(%r8,%rsi), %r10
	cmpq	%r10, %r9
	jnb	.L188
	.p2align 4,,10
	.p2align 3
.L171:
	movzwl	(%rdi,%rdx,2), %eax
	movl	%eax, %ecx
	shrw	$7, %ax
	andl	$127, %ecx
	andl	$127, %eax
	cmpl	%ecx, %eax
	movl	%ecx, %r9d
	cmovle	%eax, %r9d
	cmpl	$39, %r9d
	jle	.L183
	cmpl	%ecx, %eax
	cmovl	%ecx, %eax
	cmpl	$100, %eax
	setle	(%r8,%rdx)
	incq	%rdx
	cmpq	%rdx, %rsi
	jne	.L171
.L198:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L183:
	.cfi_restore_state
	movb	$0, (%r8,%rdx)
	incq	%rdx
	cmpq	%rdx, %rsi
	jne	.L171
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L188:
	.cfi_restore_state
	cmpq	$62, %rcx
	jbe	.L187
	movl	$127, %ebx
	movq	%rax, %r10
	vmovdqa64	.LC10(%rip), %zmm10
	xorl	%ecx, %ecx
	vpbroadcastw	%ebx, %zmm9
	movl	$100, %ebx
	andq	$-64, %r10
	vpbroadcastd	%ebx, %zmm8
	movl	$1, %ebx
	vpbroadcastd	%ebx, %zmm7
	movl	$39, %ebx
	vpbroadcastd	%ebx, %zmm6
.L175:
	vpsrlw	$7, (%r9,%rcx,2), %zmm1
	vpandq	(%r9,%rcx,2), %zmm9, %zmm3
	vpsrlw	$7, 64(%r9,%rcx,2), %zmm0
	vpandq	64(%r9,%rcx,2), %zmm9, %zmm2
	vpandq	%zmm9, %zmm1, %zmm1
	vpmovzxwd	%ymm3, %zmm5
	vextracti64x4	$0x1, %zmm3, %ymm3
	vpmovzxwd	%ymm1, %zmm11
	vpandq	%zmm9, %zmm0, %zmm0
	vextracti64x4	$0x1, %zmm1, %ymm1
	vpminsd	%zmm11, %zmm5, %zmm16
	vpmaxsd	%zmm11, %zmm5, %zmm5
	vpmovzxwd	%ymm2, %zmm4
	vpcmpd	$2, %zmm8, %zmm5, %k1
	vpmovzxwd	%ymm1, %zmm1
	vpmovzxwd	%ymm0, %zmm12
	vpmovzxwd	%ymm3, %zmm3
	vextracti64x4	$0x1, %zmm2, %ymm2
	vextracti64x4	$0x1, %zmm0, %ymm0
	vpmovzxwd	%ymm0, %zmm0
	vpminsd	%zmm1, %zmm3, %zmm15
	vpmovzxwd	%ymm2, %zmm2
	vpmaxsd	%zmm1, %zmm3, %zmm3
	vpminsd	%zmm0, %zmm2, %zmm13
	vpcmpd	$6, %zmm6, %zmm15, %k0
	vpmaxsd	%zmm0, %zmm2, %zmm2
	vmovdqa32	%zmm7, %zmm0{%k1}{z}
	vpminsd	%zmm12, %zmm4, %zmm14
	vpcmpd	$2, %zmm8, %zmm3, %k1
	vpcmpd	$6, %zmm6, %zmm14, %k2
	vpmaxsd	%zmm12, %zmm4, %zmm4
	vmovdqa32	%zmm7, %zmm3{%k1}{z}
	vpcmpd	$2, %zmm8, %zmm4, %k1
	vpermt2w	%zmm3, %zmm10, %zmm0
	vpmovwb	%zmm0, %ymm0
	vmovdqa32	%zmm7, %zmm1{%k1}{z}
	vpcmpd	$2, %zmm8, %zmm2, %k1
	vmovdqa32	%zmm7, %zmm2{%k1}{z}
	vpcmpd	$6, %zmm6, %zmm16, %k1
	vpermt2w	%zmm2, %zmm10, %zmm1
	vpmovwb	%zmm1, %ymm1
	kunpckwd	%k1, %k0, %k0
	vpcmpd	$6, %zmm6, %zmm13, %k1
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	kunpckwd	%k2, %k1, %k1
	kunpckdq	%k0, %k1, %k1
	vmovdqu8	%zmm0, %zmm1{%k1}{z}
	vmovdqu8	%zmm1, (%r11,%rcx)
	addq	$64, %rcx
	cmpq	%rcx, %r10
	jne	.L175
	leaq	(%rdx,%r10), %r9
	movq	%r9, %rdx
	cmpq	%r10, %rax
	je	.L197
	subq	%r10, %rax
	leaq	-1(%rax), %rcx
	cmpq	$30, %rcx
	jbe	.L181
.L174:
	leaq	(%rdi,%r9,2), %rcx
	vmovdqu16	(%rcx), %ymm4
	vmovdqu16	32(%rcx), %ymm3
	movl	$127, %ecx
	vpbroadcastw	%ecx, %ymm6
	movl	$100, %ecx
	vpand	%ymm6, %ymm4, %ymm2
	vpsrlw	$7, %ymm4, %ymm4
	vpand	%ymm6, %ymm3, %ymm1
	vpsrlw	$7, %ymm3, %ymm3
	vpand	%ymm6, %ymm4, %ymm4
	vpmovzxwd	%xmm2, %ymm0
	vpand	%ymm6, %ymm3, %ymm3
	vpmovzxwd	%xmm1, %ymm5
	vpmovzxwd	%xmm4, %ymm6
	vpmovzxwd	%xmm3, %ymm7
	vextracti128	$0x1, %ymm2, %xmm2
	vextracti128	$0x1, %ymm1, %xmm1
	vextracti128	$0x1, %ymm4, %xmm4
	vextracti128	$0x1, %ymm3, %xmm3
	vpmovzxwd	%xmm2, %ymm2
	vpmovzxwd	%xmm4, %ymm4
	vpmovzxwd	%xmm3, %ymm3
	vpmovzxwd	%xmm1, %ymm1
	vpminsd	%ymm4, %ymm2, %ymm10
	vpminsd	%ymm3, %ymm1, %ymm8
	vpminsd	%ymm6, %ymm0, %ymm11
	vpminsd	%ymm7, %ymm5, %ymm9
	vpmaxsd	%ymm4, %ymm2, %ymm2
	vpmaxsd	%ymm3, %ymm1, %ymm1
	vpbroadcastd	%ecx, %ymm4
	movl	$1, %ecx
	vpmaxsd	%ymm7, %ymm5, %ymm5
	vpmaxsd	%ymm6, %ymm0, %ymm0
	vpcmpgtd	%ymm4, %ymm2, %ymm2
	vpcmpgtd	%ymm4, %ymm0, %ymm0
	vpcmpgtd	%ymm4, %ymm5, %ymm5
	vpbroadcastd	%ecx, %ymm3
	movl	$39, %ecx
	vpcmpgtd	%ymm4, %ymm1, %ymm1
	vpandn	%ymm3, %ymm2, %ymm2
	vpandn	%ymm3, %ymm0, %ymm0
	vpandn	%ymm3, %ymm5, %ymm5
	vpandn	%ymm3, %ymm1, %ymm1
	vpbroadcastd	%ecx, %ymm3
	movl	$255, %ecx
	vpcmpd	$6, %ymm3, %ymm11, %k1
	vpcmpd	$6, %ymm3, %ymm10, %k0
	vpcmpd	$6, %ymm3, %ymm9, %k2
	kunpckbw	%k1, %k0, %k0
	vpcmpd	$6, %ymm3, %ymm8, %k1
	vmovdqa	.LC16(%rip), %ymm3
	vpermt2w	%ymm2, %ymm3, %ymm0
	vpermi2w	%ymm1, %ymm5, %ymm3
	vpbroadcastw	%ecx, %ymm1
	movq	%rax, %rcx
	kunpckbw	%k2, %k1, %k1
	kunpckwd	%k0, %k1, %k1
	vpand	%ymm0, %ymm1, %ymm0
	vpand	%ymm3, %ymm1, %ymm1
	vpackuswb	%ymm1, %ymm0, %ymm0
	andq	$-32, %rcx
	vpermq	$216, %ymm0, %ymm0
	addq	%rcx, %rdx
	vmovdqu8	%ymm0, %ymm1{%k1}{z}
	vmovdqu8	%ymm1, (%r8,%r9)
	testb	$31, %al
	je	.L197
.L181:
	movzwl	(%rdi,%rdx,2), %eax
	movl	%eax, %ecx
	shrw	$7, %ax
	andl	$127, %ecx
	andl	$127, %eax
	cmpl	%eax, %ecx
	movl	%eax, %r9d
	cmovle	%ecx, %r9d
	cmpl	$39, %r9d
	jg	.L180
	movb	$0, (%r8,%rdx)
	incq	%rdx
	cmpq	%rsi, %rdx
	jb	.L181
.L197:
	vzeroupper
.L200:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L180:
	.cfi_restore_state
	cmpl	%eax, %ecx
	cmovl	%eax, %ecx
	cmpl	$100, %ecx
	setle	(%r8,%rdx)
	incq	%rdx
	cmpq	%rsi, %rdx
	jb	.L181
	vzeroupper
	jmp	.L200
	.p2align 4,,10
	.p2align 3
.L168:
	incq	%rax
	xorl	%edx, %edx
	jmp	.L186
	.p2align 4,,10
	.p2align 3
.L187:
	movq	%rdx, %r9
	jmp	.L174
	.cfi_endproc
.LFE48:
	.size	main._omp_fn.7, .-main._omp_fn.7
	.p2align 4
	.type	main._omp_fn.6, @function
main._omp_fn.6:
.LFB47:
	.cfi_startproc
	endbr64
	pushq	%rbp
	.cfi_def_cfa_offset 16
	.cfi_offset 6, -16
	movq	%rsp, %rbp
	.cfi_def_cfa_register 6
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	.cfi_offset 13, -24
	.cfi_offset 12, -32
	.cfi_offset 3, -40
	movq	(%rdi), %r12
	andq	$-64, %rsp
	testq	%r12, %r12
	je	.L230
	movq	%rdi, %r13
	call	omp_get_num_threads@PLT
	movl	%eax, %ebx
	call	omp_get_thread_num@PLT
	movslq	%ebx, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%r12, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L203
.L216:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rdi
	cmpq	%rdi, %rdx
	jnb	.L230
	leaq	-1(%rax), %rsi
	movq	16(%r13), %r9
	movq	8(%r13), %r8
	cmpq	$30, %rsi
	jbe	.L214
	leaq	(%r9,%rdx), %r10
	leaq	(%r8,%rdi,2), %r11
	leaq	(%r8,%rdx,2), %rcx
	cmpq	%r11, %r10
	jnb	.L218
	leaq	(%r9,%rdi), %r11
	cmpq	%r11, %rcx
	jnb	.L218
	.p2align 4,,10
	.p2align 3
.L214:
	movzwl	(%r8,%rdx,2), %eax
	movb	%al, (%r9,%rdx)
	incq	%rdx
	cmpq	%rdx, %rdi
	jne	.L214
.L230:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L203:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L216
	.p2align 4,,10
	.p2align 3
.L218:
	cmpq	$62, %rsi
	jbe	.L217
	movq	%rax, %r11
	xorl	%esi, %esi
	andq	$-64, %r11
	.p2align 4,,10
	.p2align 3
.L208:
	vmovdqu16	(%rcx,%rsi,2), %zmm2
	vmovdqu16	64(%rcx,%rsi,2), %zmm3
	vpmovwb	%zmm2, %ymm0
	vpmovwb	%zmm3, %ymm1
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	vmovdqu8	%zmm0, (%r10,%rsi)
	addq	$64, %rsi
	cmpq	%r11, %rsi
	jne	.L208
	addq	%rsi, %rdx
	movq	%rdx, %rcx
	cmpq	%rsi, %rax
	je	.L229
	subq	%rsi, %rax
	leaq	-1(%rax), %rsi
	cmpq	$30, %rsi
	jbe	.L213
.L207:
	movl	$255, %esi
	leaq	(%r8,%rdx,2), %r10
	vpbroadcastw	%esi, %ymm0
	vpand	(%r10), %ymm0, %ymm1
	vpand	32(%r10), %ymm0, %ymm0
	vpackuswb	%ymm0, %ymm1, %ymm0
	vpermq	$216, %ymm0, %ymm0
	vmovdqu8	%ymm0, (%r9,%rdx)
	movq	%rax, %rdx
	andq	$-32, %rdx
	addq	%rdx, %rcx
	testb	$31, %al
	je	.L229
	.p2align 4,,10
	.p2align 3
.L213:
	movzwl	(%r8,%rcx,2), %eax
	movb	%al, (%r9,%rcx)
	incq	%rcx
	cmpq	%rdi, %rcx
	jb	.L213
.L229:
	vzeroupper
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
.L217:
	.cfi_restore_state
	movq	%rdx, %rcx
	jmp	.L207
	.cfi_endproc
.LFE47:
	.size	main._omp_fn.6, .-main._omp_fn.6
	.p2align 4
	.type	main._omp_fn.8, @function
main._omp_fn.8:
.LFB49:
	.cfi_startproc
	endbr64
	pushq	%rbp
	.cfi_def_cfa_offset 16
	.cfi_offset 6, -16
	movq	%rsp, %rbp
	.cfi_def_cfa_register 6
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	.cfi_offset 13, -24
	.cfi_offset 12, -32
	.cfi_offset 3, -40
	movq	(%rdi), %r12
	andq	$-64, %rsp
	testq	%r12, %r12
	je	.L261
	movq	%rdi, %r13
	call	omp_get_num_threads@PLT
	movl	%eax, %ebx
	call	omp_get_thread_num@PLT
	movslq	%ebx, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%r12, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L234
.L247:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rdi
	cmpq	%rdi, %rdx
	jnb	.L261
	leaq	-1(%rax), %rsi
	movq	16(%r13), %r9
	movq	8(%r13), %r8
	cmpq	$30, %rsi
	jbe	.L245
	leaq	(%r9,%rdx), %r10
	leaq	(%r8,%rdi,2), %r11
	leaq	(%r8,%rdx,2), %rcx
	cmpq	%r11, %r10
	jnb	.L249
	leaq	(%r9,%rdi), %r11
	cmpq	%r11, %rcx
	jnb	.L249
	.p2align 4,,10
	.p2align 3
.L245:
	movzwl	(%r8,%rdx,2), %eax
	movb	%al, (%r9,%rdx)
	incq	%rdx
	cmpq	%rdx, %rdi
	jne	.L245
.L261:
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
	.p2align 4,,10
	.p2align 3
.L234:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L247
	.p2align 4,,10
	.p2align 3
.L249:
	cmpq	$62, %rsi
	jbe	.L248
	movq	%rax, %r11
	xorl	%esi, %esi
	andq	$-64, %r11
	.p2align 4,,10
	.p2align 3
.L239:
	vmovdqu16	(%rcx,%rsi,2), %zmm2
	vmovdqu16	64(%rcx,%rsi,2), %zmm3
	vpmovwb	%zmm2, %ymm0
	vpmovwb	%zmm3, %ymm1
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	vmovdqu8	%zmm0, (%r10,%rsi)
	addq	$64, %rsi
	cmpq	%r11, %rsi
	jne	.L239
	addq	%rsi, %rdx
	movq	%rdx, %rcx
	cmpq	%rsi, %rax
	je	.L260
	subq	%rsi, %rax
	leaq	-1(%rax), %rsi
	cmpq	$30, %rsi
	jbe	.L244
.L238:
	movl	$255, %esi
	leaq	(%r8,%rdx,2), %r10
	vpbroadcastw	%esi, %ymm0
	vpand	(%r10), %ymm0, %ymm1
	vpand	32(%r10), %ymm0, %ymm0
	vpackuswb	%ymm0, %ymm1, %ymm0
	vpermq	$216, %ymm0, %ymm0
	vmovdqu8	%ymm0, (%r9,%rdx)
	movq	%rax, %rdx
	andq	$-32, %rdx
	addq	%rdx, %rcx
	testb	$31, %al
	je	.L260
	.p2align 4,,10
	.p2align 3
.L244:
	movzwl	(%r8,%rcx,2), %eax
	movb	%al, (%r9,%rcx)
	incq	%rcx
	cmpq	%rdi, %rcx
	jb	.L244
.L260:
	vzeroupper
	leaq	-24(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%rbp
	.cfi_remember_state
	.cfi_def_cfa 7, 8
	ret
.L248:
	.cfi_restore_state
	movq	%rdx, %rcx
	jmp	.L238
	.cfi_endproc
.LFE49:
	.size	main._omp_fn.8, .-main._omp_fn.8
	.p2align 4
	.type	main._omp_fn.9, @function
main._omp_fn.9:
.LFB50:
	.cfi_startproc
	endbr64
	pushq	%r12
	.cfi_def_cfa_offset 16
	.cfi_offset 12, -16
	pushq	%rbp
	.cfi_def_cfa_offset 24
	.cfi_offset 6, -24
	pushq	%rbx
	.cfi_def_cfa_offset 32
	.cfi_offset 3, -32
	movq	(%rdi), %rbx
	testq	%rbx, %rbx
	je	.L268
	movq	%rdi, %r12
	call	omp_get_num_threads@PLT
	movl	%eax, %ebp
	call	omp_get_thread_num@PLT
	movslq	%ebp, %rsi
	xorl	%edx, %edx
	movslq	%eax, %rcx
	movq	%rbx, %rax
	divq	%rsi
	cmpq	%rdx, %rcx
	jb	.L265
.L267:
	imulq	%rax, %rcx
	addq	%rcx, %rdx
	leaq	(%rax,%rdx), %rcx
	cmpq	%rcx, %rdx
	jnb	.L268
	movq	16(%r12), %rdi
	popq	%rbx
	.cfi_remember_state
	.cfi_def_cfa_offset 24
	xorl	%esi, %esi
	popq	%rbp
	.cfi_def_cfa_offset 16
	addq	%rdx, %rdi
	popq	%r12
	.cfi_def_cfa_offset 8
	movq	%rax, %rdx
	jmp	memset@PLT
	.p2align 4,,10
	.p2align 3
.L268:
	.cfi_restore_state
	popq	%rbx
	.cfi_remember_state
	.cfi_def_cfa_offset 24
	popq	%rbp
	.cfi_def_cfa_offset 16
	popq	%r12
	.cfi_def_cfa_offset 8
	ret
	.p2align 4,,10
	.p2align 3
.L265:
	.cfi_restore_state
	incq	%rax
	xorl	%edx, %edx
	jmp	.L267
	.cfi_endproc
.LFE50:
	.size	main._omp_fn.9, .-main._omp_fn.9
	.section	.rodata.str1.1,"aMS",@progbits,1
.LC23:
	.string	"COPY-CLASS"
.LC24:
	.string	"SLOW"
.LC28:
	.string	"threads=%d n=%zu\n"
.LC34:
	.string	"A"
	.section	.rodata.str1.8,"aMS",@progbits,1
	.align 8
.LC35:
	.string	"%s  mism %d/65536  ratio %.3fx copy  %s\n"
	.section	.rodata.str1.1
.LC36:
	.string	"B"
.LC37:
	.string	"C"
.LC38:
	.string	"D"
.LC39:
	.string	"E"
	.section	.text.startup,"ax",@progbits
	.p2align 4
	.globl	main
	.type	main, @function
main:
.LFB40:
	.cfi_startproc
	endbr64
	leaq	8(%rsp), %r10
	.cfi_def_cfa 10, 0
	andq	$-64, %rsp
	pushq	-8(%r10)
	pushq	%rbp
	movq	%rsp, %rbp
	.cfi_escape 0x10,0x6,0x2,0x76,0
	pushq	%r15
	pushq	%r14
	pushq	%r13
	.cfi_escape 0x10,0xf,0x2,0x76,0x78
	.cfi_escape 0x10,0xe,0x2,0x76,0x70
	.cfi_escape 0x10,0xd,0x2,0x76,0x68
	movl	$5, %r13d
	pushq	%r12
	.cfi_escape 0x10,0xc,0x2,0x76,0x60
	movl	$268435456, %r12d
	pushq	%r10
	.cfi_escape 0xf,0x3,0x76,0x58,0x6
	pushq	%rbx
	addq	$-128, %rsp
	.cfi_escape 0x10,0x3,0x2,0x76,0x50
	movq	%fs:40, %rax
	movq	%rax, -56(%rbp)
	xorl	%eax, %eax
	cmpl	$1, %edi
	jg	.L342
.L271:
	leaq	(%r12,%r12), %r14
	movl	$64, %edi
	movq	%r14, %rsi
	call	aligned_alloc@PLT
	movq	%r12, %rsi
	movl	$64, %edi
	movq	%rax, %rbx
	call	aligned_alloc@PLT
	vmovq	%rbx, %xmm5
	leaq	(%rbx,%r14), %rsi
	movabsq	$88172645463325252, %rdx
	vpinsrq	$1, %rax, %xmm5, %xmm5
	movq	%rbx, %rax
	vmovdqa	%xmm5, -112(%rbp)
	.p2align 4,,10
	.p2align 3
.L272:
	movq	%rdx, %rcx
	addq	$2, %rax
	salq	$13, %rcx
	xorq	%rcx, %rdx
	movq	%rdx, %rcx
	shrq	$7, %rcx
	xorq	%rdx, %rcx
	movq	%rcx, %rdx
	salq	$17, %rdx
	xorq	%rcx, %rdx
	movw	%dx, -2(%rax)
	cmpq	%rsi, %rax
	jne	.L272
	vmovdqa64	.LC26(%rip), %zmm0
	vmovdqa64	%zmm0, T(%rip)
	vmovdqa64	.LC27(%rip), %zmm0
	vmovdqa64	%zmm0, 64+T(%rip)
	vzeroupper
	call	omp_get_max_threads@PLT
	movq	%r12, %rcx
	leaq	.LC28(%rip), %rsi
	movl	$2, %edi
	movl	%eax, %edx
	xorl	%eax, %eax
	call	__printf_chk@PLT
	movl	$32, %edx
	vmovdqa32	.LC21(%rip), %zmm5
	xorl	%eax, %eax
	vpbroadcastd	%edx, %zmm10
	movl	$16, %edx
	vpxor	%xmm1, %xmm1, %xmm1
	vpbroadcastd	%edx, %zmm9
	movl	$127, %edx
	vpbroadcastw	%edx, %zmm8
	movl	$127, %edx
	vpbroadcastd	%edx, %zmm7
	movl	$1, %edx
	vpbroadcastd	%edx, %zmm6
	.p2align 4,,10
	.p2align 3
.L273:
	vmovdqa32	%zmm5, %zmm2
	vmovdqa64	.LC10(%rip), %zmm0
	incl	%eax
	vpaddd	%zmm10, %zmm5, %zmm5
	vpaddd	%zmm9, %zmm2, %zmm4
	vpsrld	$7, %zmm2, %zmm3
	vpermi2w	%zmm4, %zmm2, %zmm0
	vpsrld	$7, %zmm4, %zmm4
	vpsrlw	$7, %zmm0, %zmm0
	vpandq	%zmm8, %zmm0, %zmm0
	vpmovzxwd	%ymm0, %zmm2
	vextracti64x4	$0x1, %zmm0, %ymm0
	vpternlogd	$120, %zmm3, %zmm7, %zmm2
	vpmovzxwd	%ymm0, %zmm0
	vpandd	%zmm6, %zmm2, %zmm2
	vpternlogd	$120, %zmm4, %zmm7, %zmm0
	vpaddd	%zmm1, %zmm2, %zmm1
	vpandd	%zmm6, %zmm0, %zmm0
	vpaddd	%zmm1, %zmm0, %zmm1
	cmpl	$2048, %eax
	jne	.L273
	vmovdqa	%ymm1, %ymm0
	vextracti32x8	$0x1, %zmm1, %ymm1
	vpaddd	%ymm1, %ymm0, %ymm1
	vmovdqa	%xmm1, %xmm0
	vextracti128	$0x1, %ymm1, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vpsrldq	$8, %xmm0, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vpsrldq	$4, %xmm0, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vmovd	%xmm0, %ecx
	testl	%r13d, %r13d
	jle	.L308
	vmovsd	.LC22(%rip), %xmm0
	vmovsd	.LC32(%rip), %xmm7
	movl	%ecx, -136(%rbp)
	xorl	%r14d, %r14d
	leaq	-80(%rbp), %rbx
	leaq	main._omp_fn.0(%rip), %r15
	vmovsd	%xmm0, -96(%rbp)
	vmovsd	%xmm7, -88(%rbp)
	vzeroupper
	.p2align 4,,10
	.p2align 3
.L277:
	movq	%rbx, %rsi
	movl	$1, %edi
	vmovsd	%xmm0, -128(%rbp)
	incl	%r14d
	call	clock_gettime@PLT
	vxorpd	%xmm6, %xmm6, %xmm6
	vmovdqa	-112(%rbp), %xmm7
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm6, %xmm1
	xorl	%edx, %edx
	movq	%rbx, %rsi
	movq	%r15, %rdi
	vmovdqu	%xmm7, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm6, %xmm1
	movq	%r12, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -120(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm6, %xmm6, %xmm6
	movq	%rbx, %rsi
	movl	$1, %edi
	vcvtsi2sdq	-80(%rbp), %xmm6, %xmm2
	vcvtsi2sdq	-72(%rbp), %xmm6, %xmm1
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-120(%rbp), %xmm1, %xmm1
	vminsd	-96(%rbp), %xmm1, %xmm4
	vmovsd	%xmm4, -96(%rbp)
	call	clock_gettime@PLT
	vxorpd	%xmm6, %xmm6, %xmm6
	vmovdqa	-112(%rbp), %xmm7
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm6, %xmm1
	xorl	%edx, %edx
	leaq	main._omp_fn.1(%rip), %rdi
	movq	%rbx, %rsi
	vmovdqu	%xmm7, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm6, %xmm1
	movq	%r12, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -120(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm6, %xmm6, %xmm6
	vmovsd	-128(%rbp), %xmm0
	vcvtsi2sdq	-72(%rbp), %xmm6, %xmm1
	vcvtsi2sdq	-80(%rbp), %xmm6, %xmm2
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-120(%rbp), %xmm1, %xmm1
	vminsd	%xmm0, %xmm1, %xmm0
	cmpl	%r14d, %r13d
	jne	.L277
	vmovsd	.LC33(%rip), %xmm1
	vdivsd	-96(%rbp), %xmm0, %xmm0
	leaq	.LC23(%rip), %r8
	leaq	.LC24(%rip), %rax
	movl	-136(%rbp), %ecx
	vcomisd	%xmm0, %xmm1
	cmovbe	%rax, %r8
.L274:
	leaq	.LC34(%rip), %rdx
	leaq	.LC35(%rip), %rsi
	movl	$2, %edi
	movl	$1, %eax
	call	__printf_chk@PLT
	movl	$32, %edx
	vmovdqa32	.LC21(%rip), %zmm9
	vmovdqa32	.LC7(%rip), %zmm8
	vpbroadcastd	%edx, %zmm13
	movl	$16, %edx
	vpxor	%xmm5, %xmm5, %xmm5
	xorl	%eax, %eax
	vpbroadcastd	%edx, %zmm12
	movl	$127, %edx
	vpternlogd	$0xFF, %zmm10, %zmm10, %zmm10
	vpbroadcastd	%edx, %zmm7
	vpbroadcastw	%edx, %zmm11
	movl	$-1840700269, %edx
	vpbroadcastd	%edx, %zmm4
	movl	$3, %edx
	vpbroadcastd	%edx, %zmm6
	.p2align 4,,10
	.p2align 3
.L279:
	vmovdqa32	%zmm9, %zmm0
	vmovdqa64	.LC10(%rip), %zmm17
	incl	%eax
	vpaddd	%zmm13, %zmm9, %zmm9
	vpaddd	%zmm12, %zmm0, %zmm1
	vpsrld	$7, %zmm0, %zmm2
	vpandd	%zmm7, %zmm0, %zmm15
	vpsrld	$7, %zmm1, %zmm3
	vpandd	%zmm7, %zmm1, %zmm14
	vpermt2w	%zmm1, %zmm17, %zmm0
	vpandd	%zmm7, %zmm3, %zmm3
	vpsrlw	$7, %zmm0, %zmm0
	vpandd	%zmm7, %zmm2, %zmm2
	vpmulld	%zmm14, %zmm3, %zmm3
	vpmulld	%zmm15, %zmm2, %zmm2
	vpandq	%zmm11, %zmm0, %zmm0
	vpmovzxwd	%ymm0, %zmm1
	vextracti64x4	$0x1, %zmm0, %ymm0
	vpmulld	%zmm15, %zmm1, %zmm1
	vpmovzxwd	%ymm0, %zmm0
	vpmulld	%zmm14, %zmm0, %zmm0
	vpsrlq	$32, %zmm3, %zmm15
	vpmuldq	%zmm4, %zmm3, %zmm14
	vpmuldq	%zmm4, %zmm15, %zmm15
	vpermt2d	%zmm15, %zmm8, %zmm14
	vpaddd	%zmm3, %zmm14, %zmm14
	vpsrad	$2, %zmm14, %zmm14
	vpslld	$3, %zmm14, %zmm15
	vpsubd	%zmm14, %zmm15, %zmm14
	vpsubd	%zmm14, %zmm3, %zmm3
	vpsrlq	$32, %zmm0, %zmm14
	vpmuldq	%zmm4, %zmm14, %zmm14
	vpcmpd	$0, %zmm6, %zmm3, %k1
	vpmuldq	%zmm4, %zmm0, %zmm3
	vpermt2d	%zmm14, %zmm8, %zmm3
	vpaddd	%zmm0, %zmm3, %zmm3
	vpsrad	$2, %zmm3, %zmm3
	vpslld	$3, %zmm3, %zmm14
	vpsubd	%zmm3, %zmm14, %zmm3
	vpsubd	%zmm3, %zmm0, %zmm0
	vpsrlq	$32, %zmm2, %zmm3
	vpcmpd	$0, %zmm6, %zmm0, %k0
	vpmuldq	%zmm4, %zmm3, %zmm3
	vpmuldq	%zmm4, %zmm2, %zmm0
	kxorw	%k0, %k1, %k1
	vpermt2d	%zmm3, %zmm8, %zmm0
	vpaddd	%zmm2, %zmm0, %zmm0
	vpsrad	$2, %zmm0, %zmm0
	vpslld	$3, %zmm0, %zmm3
	vpsubd	%zmm0, %zmm3, %zmm0
	vpsubd	%zmm0, %zmm2, %zmm2
	vpmuldq	%zmm4, %zmm1, %zmm0
	vpcmpd	$0, %zmm6, %zmm2, %k2
	vpsrlq	$32, %zmm1, %zmm2
	vpmuldq	%zmm4, %zmm2, %zmm2
	vpermt2d	%zmm2, %zmm8, %zmm0
	vpaddd	%zmm1, %zmm0, %zmm0
	vpsrad	$2, %zmm0, %zmm0
	vpslld	$3, %zmm0, %zmm2
	vpsubd	%zmm0, %zmm2, %zmm0
	vpsubd	%zmm0, %zmm1, %zmm1
	vpcmpd	$0, %zmm6, %zmm1, %k0
	kxorw	%k0, %k2, %k2
	vmovdqa32	%zmm10, %zmm0{%k2}{z}
	vpsubd	%zmm0, %zmm5, %zmm5
	vmovdqa32	%zmm10, %zmm0{%k1}{z}
	vpsubd	%zmm0, %zmm5, %zmm5
	cmpl	$2048, %eax
	jne	.L279
	vmovdqa	%ymm5, %ymm1
	vextracti32x8	$0x1, %zmm5, %ymm5
	vpaddd	%ymm5, %ymm1, %ymm1
	vmovdqa	%xmm1, %xmm0
	vextracti128	$0x1, %ymm1, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vpsrldq	$8, %xmm0, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vpsrldq	$4, %xmm0, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vmovd	%xmm0, %ecx
	testl	%r13d, %r13d
	jle	.L280
	vmovsd	.LC22(%rip), %xmm7
	vmovsd	.LC32(%rip), %xmm4
	movl	%ecx, -136(%rbp)
	xorl	%r14d, %r14d
	leaq	-80(%rbp), %rbx
	leaq	main._omp_fn.3(%rip), %r15
	vmovsd	%xmm7, -144(%rbp)
	vmovsd	%xmm7, %xmm7, %xmm0
	vmovsd	%xmm7, -96(%rbp)
	vmovsd	%xmm4, -88(%rbp)
	vzeroupper
	jmp	.L283
	.p2align 4,,10
	.p2align 3
.L314:
	movl	%eax, %r14d
.L283:
	movq	%rbx, %rsi
	movl	$1, %edi
	vmovsd	%xmm0, -128(%rbp)
	call	clock_gettime@PLT
	vxorpd	%xmm5, %xmm5, %xmm5
	vmovdqa	-112(%rbp), %xmm4
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm5, %xmm1
	xorl	%edx, %edx
	leaq	main._omp_fn.2(%rip), %rdi
	movq	%rbx, %rsi
	vmovdqu	%xmm4, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm5, %xmm1
	movq	%r12, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -120(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm5, %xmm5, %xmm5
	movq	%rbx, %rsi
	movl	$1, %edi
	vcvtsi2sdq	-80(%rbp), %xmm5, %xmm2
	vcvtsi2sdq	-72(%rbp), %xmm5, %xmm1
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-120(%rbp), %xmm1, %xmm1
	vminsd	-96(%rbp), %xmm1, %xmm7
	vmovsd	%xmm7, -96(%rbp)
	call	clock_gettime@PLT
	vxorpd	%xmm5, %xmm5, %xmm5
	vmovdqa	-112(%rbp), %xmm4
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm5, %xmm1
	xorl	%edx, %edx
	movq	%rbx, %rsi
	movq	%r15, %rdi
	vmovdqu	%xmm4, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm5, %xmm1
	movq	%r12, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -120(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm5, %xmm5, %xmm5
	vmovsd	-128(%rbp), %xmm0
	leal	1(%r14), %eax
	vcvtsi2sdq	-72(%rbp), %xmm5, %xmm1
	vcvtsi2sdq	-80(%rbp), %xmm5, %xmm2
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-120(%rbp), %xmm1, %xmm1
	vminsd	%xmm0, %xmm1, %xmm0
	cmpl	%eax, %r13d
	jne	.L314
	vmovsd	.LC33(%rip), %xmm7
	vdivsd	-96(%rbp), %xmm0, %xmm0
	leaq	.LC24(%rip), %rax
	leaq	.LC23(%rip), %r8
	movl	-136(%rbp), %ecx
	leaq	.LC36(%rip), %rdx
	leaq	.LC35(%rip), %rsi
	movl	$2, %edi
	vcomisd	%xmm0, %xmm7
	vmovsd	%xmm7, -136(%rbp)
	cmovbe	%rax, %r8
	movl	$1, %eax
	xorl	%r15d, %r15d
	call	__printf_chk@PLT
	vmovsd	-144(%rbp), %xmm0
	movl	%r15d, %eax
	movl	%r14d, %r15d
	movl	%eax, %r14d
	vmovsd	%xmm0, -96(%rbp)
	vmovsd	%xmm0, -120(%rbp)
	jmp	.L290
	.p2align 4,,10
	.p2align 3
.L318:
	movl	%eax, %r14d
.L290:
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm7, %xmm7, %xmm7
	vmovdqa	-112(%rbp), %xmm5
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm7, %xmm1
	xorl	%edx, %edx
	leaq	main._omp_fn.4(%rip), %rdi
	movq	%rbx, %rsi
	vmovdqu	%xmm5, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm7, %xmm1
	movq	%r12, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -128(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm7, %xmm7, %xmm7
	movq	%rbx, %rsi
	movl	$1, %edi
	vcvtsi2sdq	-80(%rbp), %xmm7, %xmm2
	vcvtsi2sdq	-72(%rbp), %xmm7, %xmm1
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-128(%rbp), %xmm1, %xmm1
	vminsd	-96(%rbp), %xmm1, %xmm6
	vmovsd	%xmm6, -96(%rbp)
	call	clock_gettime@PLT
	vxorpd	%xmm7, %xmm7, %xmm7
	vmovdqa	-112(%rbp), %xmm5
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm7, %xmm1
	xorl	%edx, %edx
	leaq	main._omp_fn.5(%rip), %rdi
	movq	%rbx, %rsi
	vmovdqu	%xmm5, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm7, %xmm1
	movq	%r12, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -128(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm7, %xmm7, %xmm7
	leal	1(%r14), %eax
	vcvtsi2sdq	-72(%rbp), %xmm7, %xmm1
	vcvtsi2sdq	-80(%rbp), %xmm7, %xmm2
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-128(%rbp), %xmm1, %xmm1
	vminsd	-120(%rbp), %xmm1, %xmm5
	vmovsd	%xmm5, -120(%rbp)
	cmpl	%r14d, %r15d
	jne	.L318
	vmovsd	-136(%rbp), %xmm4
	vdivsd	-96(%rbp), %xmm5, %xmm0
	leaq	.LC23(%rip), %r8
	leaq	.LC24(%rip), %rax
	vcomisd	%xmm0, %xmm4
	cmovbe	%rax, %r8
.L285:
	leaq	.LC37(%rip), %rdx
	xorl	%ecx, %ecx
	movl	$2, %edi
	leaq	.LC35(%rip), %rsi
	movl	$1, %eax
	call	__printf_chk@PLT
	movl	$32, %edx
	vmovdqa32	.LC21(%rip), %zmm12
	xorl	%eax, %eax
	vpbroadcastd	%edx, %zmm15
	movl	$16, %edx
	vpxor	%xmm4, %xmm4, %xmm4
	vpbroadcastd	%edx, %zmm14
	movl	$127, %edx
	vpbroadcastd	%edx, %zmm11
	movl	$39, %edx
	vpbroadcastd	%edx, %zmm10
	movl	$100, %edx
	vpbroadcastd	%edx, %zmm9
	movl	$1, %edx
	vpbroadcastd	%edx, %zmm8
	movl	$127, %edx
	vpbroadcastw	%edx, %zmm13
	.p2align 4,,10
	.p2align 3
.L292:
	vmovdqa32	%zmm12, %zmm0
	incl	%eax
	vpaddd	%zmm15, %zmm12, %zmm12
	vpsrld	$7, %zmm0, %zmm3
	vpandd	%zmm11, %zmm0, %zmm1
	vpaddd	%zmm14, %zmm0, %zmm6
	vpandd	%zmm11, %zmm3, %zmm3
	vpsrld	$7, %zmm6, %zmm2
	vpandd	%zmm11, %zmm6, %zmm5
	vpminsd	%zmm1, %zmm3, %zmm7
	vpmaxsd	%zmm1, %zmm3, %zmm3
	vpandd	%zmm11, %zmm2, %zmm2
	vpcmpd	$2, %zmm9, %zmm3, %k1
	vpminsd	%zmm5, %zmm2, %zmm3
	vpmaxsd	%zmm5, %zmm2, %zmm2
	vpcmpd	$6, %zmm10, %zmm7, %k1{%k1}
	vmovdqa32	%zmm8, %zmm7{%k1}{z}
	vpcmpd	$2, %zmm9, %zmm2, %k1
	vmovdqa64	.LC10(%rip), %zmm2
	vpermt2w	%zmm6, %zmm2, %zmm0
	vpsrlw	$7, %zmm0, %zmm0
	vpcmpd	$6, %zmm10, %zmm3, %k1{%k1}
	vpandq	%zmm13, %zmm0, %zmm0
	vpmovzxwd	%ymm0, %zmm2
	vextracti64x4	$0x1, %zmm0, %ymm0
	vpminsd	%zmm2, %zmm1, %zmm16
	vpmaxsd	%zmm2, %zmm1, %zmm1
	vmovdqa32	%zmm8, %zmm3{%k1}{z}
	vpcmpd	$2, %zmm9, %zmm1, %k1
	vpmovzxwd	%ymm0, %zmm0
	vpminsd	%zmm5, %zmm0, %zmm6
	vpmaxsd	%zmm5, %zmm0, %zmm0
	vmovdqa32	%zmm8, %zmm1{%k1}{z}
	vpcmpd	$2, %zmm9, %zmm0, %k1
	vmovdqa32	%zmm8, %zmm2{%k1}{z}
	vpcmpd	$6, %zmm10, %zmm16, %k1
	vpxord	%zmm1, %zmm7, %zmm7{%k1}
	vpcmpd	$6, %zmm10, %zmm6, %k1
	vpaddd	%zmm4, %zmm7, %zmm4
	vpxord	%zmm2, %zmm3, %zmm3{%k1}
	vpaddd	%zmm4, %zmm3, %zmm4
	cmpl	$2048, %eax
	jne	.L292
	vmovdqa	%ymm4, %ymm1
	vextracti32x8	$0x1, %zmm4, %ymm4
	vpaddd	%ymm4, %ymm1, %ymm1
	vmovdqa	%xmm1, %xmm0
	vextracti128	$0x1, %ymm1, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vpsrldq	$8, %xmm0, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vpsrldq	$4, %xmm0, %xmm1
	vpaddd	%xmm1, %xmm0, %xmm0
	vmovd	%xmm0, %ecx
	testl	%r13d, %r13d
	jle	.L293
	vmovsd	.LC22(%rip), %xmm4
	vmovsd	.LC32(%rip), %xmm7
	movl	%ecx, -136(%rbp)
	xorl	%r14d, %r14d
	leaq	-80(%rbp), %rbx
	leaq	main._omp_fn.6(%rip), %r15
	vmovsd	%xmm4, -144(%rbp)
	vmovsd	%xmm4, %xmm4, %xmm0
	vmovsd	%xmm4, -96(%rbp)
	vmovsd	%xmm7, -88(%rbp)
	vzeroupper
	jmp	.L296
	.p2align 4,,10
	.p2align 3
.L322:
	movl	%eax, %r14d
.L296:
	movq	%rbx, %rsi
	movl	$1, %edi
	vmovsd	%xmm0, -128(%rbp)
	call	clock_gettime@PLT
	vxorpd	%xmm4, %xmm4, %xmm4
	vmovdqa	-112(%rbp), %xmm5
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm4, %xmm1
	xorl	%edx, %edx
	movq	%rbx, %rsi
	movq	%r15, %rdi
	vmovdqu	%xmm5, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm4, %xmm1
	movq	%r12, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -120(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm4, %xmm4, %xmm4
	movq	%rbx, %rsi
	movl	$1, %edi
	vcvtsi2sdq	-80(%rbp), %xmm4, %xmm2
	vcvtsi2sdq	-72(%rbp), %xmm4, %xmm1
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-120(%rbp), %xmm1, %xmm1
	vminsd	-96(%rbp), %xmm1, %xmm6
	vmovsd	%xmm6, -96(%rbp)
	call	clock_gettime@PLT
	vxorpd	%xmm4, %xmm4, %xmm4
	vmovdqa	-112(%rbp), %xmm5
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm4, %xmm1
	xorl	%edx, %edx
	leaq	main._omp_fn.7(%rip), %rdi
	movq	%rbx, %rsi
	vmovdqu	%xmm5, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm4, %xmm1
	movq	%r12, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -120(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm4, %xmm4, %xmm4
	vmovsd	-128(%rbp), %xmm0
	leal	1(%r14), %eax
	vcvtsi2sdq	-72(%rbp), %xmm4, %xmm1
	vcvtsi2sdq	-80(%rbp), %xmm4, %xmm2
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-120(%rbp), %xmm1, %xmm1
	vminsd	%xmm0, %xmm1, %xmm0
	cmpl	%eax, %r13d
	jne	.L322
	vmovsd	.LC33(%rip), %xmm5
	vdivsd	-96(%rbp), %xmm0, %xmm0
	leaq	.LC24(%rip), %rax
	leaq	.LC23(%rip), %r8
	movl	-136(%rbp), %ecx
	leaq	.LC38(%rip), %rdx
	leaq	.LC35(%rip), %rsi
	movl	$2, %edi
	vcomisd	%xmm0, %xmm5
	vmovsd	%xmm5, -136(%rbp)
	leaq	main._omp_fn.8(%rip), %r15
	cmovbe	%rax, %r8
	movl	$1, %eax
	xorl	%r13d, %r13d
	call	__printf_chk@PLT
	vmovsd	-144(%rbp), %xmm0
	movl	%r13d, %eax
	movq	%r12, %r13
	movl	%eax, %r12d
	vmovsd	%xmm0, -96(%rbp)
	jmp	.L303
	.p2align 4,,10
	.p2align 3
.L326:
	movl	%eax, %r12d
.L303:
	movq	%rbx, %rsi
	movl	$1, %edi
	vmovsd	%xmm0, -128(%rbp)
	call	clock_gettime@PLT
	vxorpd	%xmm3, %xmm3, %xmm3
	vmovdqa	-112(%rbp), %xmm7
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm3, %xmm1
	xorl	%edx, %edx
	movq	%rbx, %rsi
	movq	%r15, %rdi
	vmovdqu	%xmm7, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm3, %xmm1
	movq	%r13, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -120(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm3, %xmm3, %xmm3
	movq	%rbx, %rsi
	movl	$1, %edi
	vcvtsi2sdq	-80(%rbp), %xmm3, %xmm2
	vcvtsi2sdq	-72(%rbp), %xmm3, %xmm1
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-120(%rbp), %xmm1, %xmm1
	vminsd	-96(%rbp), %xmm1, %xmm4
	vmovsd	%xmm4, -96(%rbp)
	call	clock_gettime@PLT
	vxorpd	%xmm3, %xmm3, %xmm3
	vmovdqa	-112(%rbp), %xmm7
	xorl	%ecx, %ecx
	vcvtsi2sdq	-72(%rbp), %xmm3, %xmm1
	xorl	%edx, %edx
	leaq	main._omp_fn.9(%rip), %rdi
	movq	%rbx, %rsi
	vmovdqu	%xmm7, -72(%rbp)
	vmovsd	%xmm1, %xmm1, %xmm2
	vcvtsi2sdq	-80(%rbp), %xmm3, %xmm1
	movq	%r13, -80(%rbp)
	vfmadd132sd	-88(%rbp), %xmm1, %xmm2
	vmovsd	%xmm2, -120(%rbp)
	call	GOMP_parallel@PLT
	movq	%rbx, %rsi
	movl	$1, %edi
	call	clock_gettime@PLT
	vxorpd	%xmm3, %xmm3, %xmm3
	vmovsd	-128(%rbp), %xmm0
	leal	1(%r12), %eax
	vcvtsi2sdq	-72(%rbp), %xmm3, %xmm1
	vcvtsi2sdq	-80(%rbp), %xmm3, %xmm2
	vfmadd132sd	-88(%rbp), %xmm2, %xmm1
	vsubsd	-120(%rbp), %xmm1, %xmm1
	vminsd	%xmm0, %xmm1, %xmm0
	cmpl	%r12d, %r14d
	jne	.L326
	vmovsd	-136(%rbp), %xmm7
	vdivsd	-96(%rbp), %xmm0, %xmm0
	leaq	.LC23(%rip), %r8
	leaq	.LC24(%rip), %rax
	vcomisd	%xmm0, %xmm7
	cmovbe	%rax, %r8
.L298:
	xorl	%ecx, %ecx
	leaq	.LC39(%rip), %rdx
	movl	$2, %edi
	leaq	.LC35(%rip), %rsi
	movl	$1, %eax
	call	__printf_chk@PLT
	movq	-56(%rbp), %rax
	subq	%fs:40, %rax
	jne	.L343
	subq	$-128, %rsp
	xorl	%eax, %eax
	popq	%rbx
	popq	%r10
	.cfi_remember_state
	.cfi_def_cfa 10, 0
	popq	%r12
	popq	%r13
	popq	%r14
	popq	%r15
	popq	%rbp
	leaq	-8(%r10), %rsp
	.cfi_def_cfa 7, 8
	ret
.L342:
	.cfi_restore_state
	movl	%edi, %ebx
	movq	8(%rsi), %rdi
	movq	%rsi, %r14
	movl	$10, %edx
	xorl	%esi, %esi
	movl	$1, %r12d
	call	strtol@PLT
	shlx	%rax, %r12, %r12
	cmpl	$2, %ebx
	je	.L271
	movq	16(%r14), %rdi
	movl	$10, %edx
	xorl	%esi, %esi
	call	strtol@PLT
	movl	%eax, %r13d
	jmp	.L271
.L293:
	vmovsd	.LC25(%rip), %xmm0
	leaq	.LC23(%rip), %r8
	leaq	.LC38(%rip), %rdx
	movl	$2, %edi
	leaq	.LC35(%rip), %rsi
	movl	$1, %eax
	vzeroupper
	call	__printf_chk@PLT
	vmovsd	.LC25(%rip), %xmm0
	leaq	.LC23(%rip), %r8
	jmp	.L298
.L308:
	vmovsd	.LC25(%rip), %xmm0
	leaq	.LC23(%rip), %r8
	vzeroupper
	jmp	.L274
.L280:
	vmovsd	.LC25(%rip), %xmm0
	leaq	.LC23(%rip), %r8
	leaq	.LC36(%rip), %rdx
	movl	$2, %edi
	leaq	.LC35(%rip), %rsi
	movl	$1, %eax
	vzeroupper
	call	__printf_chk@PLT
	vmovsd	.LC25(%rip), %xmm0
	leaq	.LC23(%rip), %r8
	jmp	.L285
.L343:
	call	__stack_chk_fail@PLT
	.cfi_endproc
.LFE40:
	.size	main, .-main
	.local	T
	.comm	T,128,64
	.section	.rodata
	.align 64
.LC7:
	.long	1
	.long	17
	.long	3
	.long	19
	.long	5
	.long	21
	.long	7
	.long	23
	.long	9
	.long	25
	.long	11
	.long	27
	.long	13
	.long	29
	.long	15
	.long	31
	.align 64
.LC10:
	.value	0
	.value	2
	.value	4
	.value	6
	.value	8
	.value	10
	.value	12
	.value	14
	.value	16
	.value	18
	.value	20
	.value	22
	.value	24
	.value	26
	.value	28
	.value	30
	.value	32
	.value	34
	.value	36
	.value	38
	.value	40
	.value	42
	.value	44
	.value	46
	.value	48
	.value	50
	.value	52
	.value	54
	.value	56
	.value	58
	.value	60
	.value	62
	.section	.rodata.cst32,"aM",@progbits,32
	.align 32
.LC13:
	.long	1
	.long	9
	.long	3
	.long	11
	.long	5
	.long	13
	.long	7
	.long	15
	.set	.LC16,.LC10
	.section	.rodata
	.align 64
.LC21:
	.long	0
	.long	1
	.long	2
	.long	3
	.long	4
	.long	5
	.long	6
	.long	7
	.long	8
	.long	9
	.long	10
	.long	11
	.long	12
	.long	13
	.long	14
	.long	15
	.section	.rodata.cst8,"aM",@progbits,8
	.align 8
.LC22:
	.long	0
	.long	1104006501
	.align 8
.LC25:
	.long	0
	.long	1072693248
	.section	.rodata
	.align 64
.LC26:
	.byte	11
	.byte	48
	.byte	85
	.byte	122
	.byte	-97
	.byte	-60
	.byte	-23
	.byte	14
	.byte	51
	.byte	88
	.byte	125
	.byte	-94
	.byte	-57
	.byte	-20
	.byte	17
	.byte	54
	.byte	91
	.byte	-128
	.byte	-91
	.byte	-54
	.byte	-17
	.byte	20
	.byte	57
	.byte	94
	.byte	-125
	.byte	-88
	.byte	-51
	.byte	-14
	.byte	23
	.byte	60
	.byte	97
	.byte	-122
	.byte	-85
	.byte	-48
	.byte	-11
	.byte	26
	.byte	63
	.byte	100
	.byte	-119
	.byte	-82
	.byte	-45
	.byte	-8
	.byte	29
	.byte	66
	.byte	103
	.byte	-116
	.byte	-79
	.byte	-42
	.byte	-5
	.byte	32
	.byte	69
	.byte	106
	.byte	-113
	.byte	-76
	.byte	-39
	.byte	-2
	.byte	35
	.byte	72
	.byte	109
	.byte	-110
	.byte	-73
	.byte	-36
	.byte	1
	.byte	38
	.align 64
.LC27:
	.byte	75
	.byte	112
	.byte	-107
	.byte	-70
	.byte	-33
	.byte	4
	.byte	41
	.byte	78
	.byte	115
	.byte	-104
	.byte	-67
	.byte	-30
	.byte	7
	.byte	44
	.byte	81
	.byte	118
	.byte	-101
	.byte	-64
	.byte	-27
	.byte	10
	.byte	47
	.byte	84
	.byte	121
	.byte	-98
	.byte	-61
	.byte	-24
	.byte	13
	.byte	50
	.byte	87
	.byte	124
	.byte	-95
	.byte	-58
	.byte	-21
	.byte	16
	.byte	53
	.byte	90
	.byte	127
	.byte	-92
	.byte	-55
	.byte	-18
	.byte	19
	.byte	56
	.byte	93
	.byte	-126
	.byte	-89
	.byte	-52
	.byte	-15
	.byte	22
	.byte	59
	.byte	96
	.byte	-123
	.byte	-86
	.byte	-49
	.byte	-12
	.byte	25
	.byte	62
	.byte	99
	.byte	-120
	.byte	-83
	.byte	-46
	.byte	-9
	.byte	28
	.byte	65
	.byte	102
	.section	.rodata.cst8
	.align 8
.LC32:
	.long	-400107883
	.long	1041313291
	.align 8
.LC33:
	.long	-858993459
	.long	1073007820
	.ident	"GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0"
	.section	.note.GNU-stack,"",@progbits
	.section	.note.gnu.property,"a"
	.align 8
	.long	1f - 0f
	.long	4f - 1f
	.long	5
0:
	.string	"GNU"
1:
	.align 8
	.long	0xc0000002
	.long	3f - 2f
2:
	.long	0x3
3:
	.align 8
4:
