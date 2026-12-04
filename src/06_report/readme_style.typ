// Layout for README.pdf: left-aligned, unjustified text; compact tables.
#set par(justify: false)
#show table: set text(size: 7.5pt)
#show table: set par(justify: false)
#set table(align: left + top, inset: 4pt)
#show figure.where(kind: table): set block(breakable: true)
