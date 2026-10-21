	.file	"dec_precomp.c"
	.text
	.p2align 4
	.globl	encode_state
	.type	encode_state, @function
encode_state:
.LFB6433:
	.cfi_startproc
	endbr64
	movl	%edi, %edx
	movl	%edi, %eax
	shrw	$7, %dx
	andl	$127, %eax
	andl	$127, %edx
	shrw	$14, %di
	jne	.L3
	sall	$2, %edx
	leal	(%rax,%rax,4), %eax
	subl	%edx, %eax
	ret
	.p2align 4,,10
	.p2align 3
.L3:
	movl	$-32768, %eax
	ret
	.cfi_endproc
.LFE6433:
	.size	encode_state, .-encode_state
	.p2align 4
	.globl	decide_precomp
	.type	decide_precomp, @function
decide_precomp:
.LFB6434:
	.cfi_startproc
	endbr64
	testq	%rdx, %rdx
	je	.L12
	movl	$143, %ecx
	xorl	%eax, %eax
	vpbroadcastw	%ecx, %zmm0
	.p2align 4,,10
	.p2align 3
.L7:
	vmovdqu16	(%rdi,%rax,2), %zmm1
	movq	%rax, %rcx
	addq	$32, %rax
	shrq	$5, %rcx
	vpcmpw	$5, %zmm0, %zmm1, %k0
	kmovd	%k0, (%rsi,%rcx,4)
	cmpq	%rdx, %rax
	jb	.L7
	vzeroupper
.L12:
	ret
	.cfi_endproc
.LFE6434:
	.size	decide_precomp, .-decide_precomp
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
