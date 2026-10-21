	.file	"dec_packed.c"
	.text
	.p2align 4
	.globl	decide_packed
	.type	decide_packed, @function
decide_packed:
.LFB0:
	.cfi_startproc
	endbr64
	movq	%rsi, %r8
	movq	%rdx, %r9
	testq	%rdx, %rdx
	je	.L19
	leaq	-1(%rdx), %rax
	cmpq	$62, %rax
	jbe	.L9
	movl	$127, %ecx
	andq	$-64, %rdx
	vpxor	%xmm5, %xmm5, %xmm5
	xorl	%eax, %eax
	vpbroadcastw	%ecx, %zmm2
	movl	$-1143, %ecx
	vpbroadcastw	%ecx, %zmm4
	movl	$1, %ecx
	vpbroadcastw	%ecx, %zmm3
	.p2align 4,,10
	.p2align 3
.L4:
	vpandq	64(%rdi,%rax,2), %zmm2, %zmm1
	vpsllw	$2, %zmm1, %zmm0
	vpaddw	%zmm1, %zmm0, %zmm0
	vpsrlw	$7, 64(%rdi,%rax,2), %zmm1
	vpsllw	$3, %zmm0, %zmm0
	vpandq	%zmm2, %zmm1, %zmm1
	vpaddw	%zmm4, %zmm0, %zmm0
	vpsllw	$5, %zmm1, %zmm1
	vpsubw	%zmm1, %zmm0, %zmm0
	vpsrlw	$14, 64(%rdi,%rax,2), %zmm1
	vptestnmw	%zmm1, %zmm1, %k1
	vpandq	(%rdi,%rax,2), %zmm2, %zmm1
	vpcmpw	$6, %zmm5, %zmm0, %k1{%k1}
	vpsllw	$2, %zmm1, %zmm0
	vpaddw	%zmm1, %zmm0, %zmm0
	vpsrlw	$7, (%rdi,%rax,2), %zmm1
	vpsllw	$3, %zmm0, %zmm0
	vpandq	%zmm2, %zmm1, %zmm1
	vpaddw	%zmm4, %zmm0, %zmm0
	vpsllw	$5, %zmm1, %zmm1
	vpsubw	%zmm1, %zmm0, %zmm0
	vpsrlw	$14, (%rdi,%rax,2), %zmm1
	vptestnmw	%zmm1, %zmm1, %k2
	vmovdqu16	%zmm3, %zmm1{%k1}{z}
	vpmovwb	%zmm1, %ymm1
	vpcmpw	$6, %zmm5, %zmm0, %k2{%k2}
	vmovdqu16	%zmm3, %zmm0{%k2}{z}
	vpmovwb	%zmm0, %ymm0
	vinserti64x4	$0x1, %ymm1, %zmm0, %zmm0
	vmovdqu8	%zmm0, (%r8,%rax)
	addq	$64, %rax
	cmpq	%rdx, %rax
	jne	.L4
	cmpq	%rdx, %r9
	je	.L18
.L3:
	movq	%r9, %rcx
	subq	%rdx, %rcx
	leaq	-1(%rcx), %rax
	cmpq	$30, %rax
	jbe	.L8
	leaq	(%rdi,%rdx,2), %rax
	vmovdqu16	(%rax), %ymm2
	vmovdqu16	32(%rax), %ymm3
	movl	$127, %eax
	vpbroadcastw	%eax, %ymm1
	movl	$-1143, %eax
	vpand	%ymm1, %ymm3, %ymm4
	vpbroadcastw	%eax, %ymm5
	movl	$1, %eax
	vpsllw	$2, %ymm4, %ymm0
	vpaddw	%ymm4, %ymm0, %ymm0
	vpsrlw	$7, %ymm3, %ymm4
	vpsllw	$3, %ymm0, %ymm0
	vpsrlw	$14, %ymm3, %ymm3
	vpand	%ymm1, %ymm4, %ymm4
	vpsllw	$5, %ymm4, %ymm4
	vpaddw	%ymm5, %ymm0, %ymm0
	vpsubw	%ymm4, %ymm0, %ymm0
	vpxor	%xmm4, %xmm4, %xmm4
	vpcmpw	$0, %ymm4, %ymm3, %k1
	vpand	%ymm1, %ymm2, %ymm3
	vpcmpw	$6, %ymm4, %ymm0, %k1{%k1}
	vpsllw	$2, %ymm3, %ymm0
	vpaddw	%ymm3, %ymm0, %ymm0
	vpsrlw	$7, %ymm2, %ymm3
	vpsrlw	$14, %ymm2, %ymm2
	vpsllw	$3, %ymm0, %ymm0
	vpand	%ymm1, %ymm3, %ymm1
	vpcmpw	$0, %ymm4, %ymm2, %k2
	vpsllw	$5, %ymm1, %ymm1
	vpaddw	%ymm5, %ymm0, %ymm0
	vpsubw	%ymm1, %ymm0, %ymm0
	vpbroadcastw	%eax, %ymm2{%k1}{z}
	vpcmpw	$6, %ymm4, %ymm0, %k2{%k2}
	vpbroadcastw	%eax, %ymm0{%k2}{z}
	movl	$255, %eax
	vpbroadcastw	%eax, %ymm1
	movq	%rcx, %rax
	vpand	%ymm0, %ymm1, %ymm0
	vpand	%ymm2, %ymm1, %ymm1
	andq	$-32, %rax
	vpackuswb	%ymm1, %ymm0, %ymm0
	vpermq	$216, %ymm0, %ymm0
	vmovdqu8	%ymm0, (%r8,%rdx)
	addq	%rax, %rdx
	andl	$31, %ecx
	je	.L18
	.p2align 4,,10
	.p2align 3
.L8:
	movzwl	(%rdi,%rdx,2), %ecx
	movl	%ecx, %eax
	movl	%ecx, %esi
	andl	$127, %eax
	shrw	$2, %si
	leal	(%rax,%rax,4), %eax
	andw	$4064, %si
	leal	-1143(,%rax,8), %eax
	subl	%esi, %eax
	testw	%ax, %ax
	setg	%al
	shrw	$14, %cx
	sete	%cl
	andl	%ecx, %eax
	movb	%al, (%r8,%rdx)
	incq	%rdx
	cmpq	%r9, %rdx
	jb	.L8
.L18:
	vzeroupper
.L19:
	ret
.L9:
	xorl	%edx, %edx
	jmp	.L3
	.cfi_endproc
.LFE0:
	.size	decide_packed, .-decide_packed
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
