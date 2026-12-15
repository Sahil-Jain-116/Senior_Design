ENTRY(probe)
SECTIONS {
 .text 0x40380000 : { *(.literal .literal.*) *(.text .text.*) }
 .data 0x3fc92000 : { *(.rodata .rodata.*) *(.data .data.*) }
}
