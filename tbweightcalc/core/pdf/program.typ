// Max Strength printout: large bold centered title, 12 pt JetBrains Mono,
// 1 in margins, one week per page, footer "Generated <date>" left and
// "Page N" right. The program arrives as JSON in sys.inputs.data (built by
// tbweightcalc.core.pdf), so no text is escaped here.

#let doc = json(bytes(sys.inputs.data))

#set document(title: doc.title)
#set text(font: "JetBrains Mono", size: 12pt)
#set par(leading: 0.68em, spacing: 1em)
#set page(
  paper: "us-letter",
  margin: 1in,
  footer: context [
    #set text(size: 12pt)
    Generated #doc.generated #h(1fr) Page #counter(page).display()
  ],
)
#set list(marker: [•], indent: 1.4em, body-indent: 0.5em, spacing: 0.48em)

// Pull the title up into the top margin, as the old pandoc layout did.
#v(-0.42in)
#align(center)[#text(size: 24.88pt, weight: "bold")[#doc.title]]
#v(1.16in)

#for (index, week) in doc.weeks.enumerate() {
  if index > 0 { pagebreak() }
  block(above: 0pt, below: 0.4em, text(size: 14.4pt, weight: "bold", week.heading))
  for (i, lift) in week.lifts.enumerate() {
    block(above: if i == 0 { 1.4em } else { 2.3em }, below: 1.25em, text(weight: "bold", lift.heading))
    block(below: 1.05em, lift.one_rm)
    for (j, group) in lift.groups.enumerate() {
      if group.label != none {
        block(above: if j == 0 { 0pt } else { 1.25em }, below: 0.65em, emph(group.label))
      }
      list(..group.sets.map(s => if s.top { strong(s.text) } else { s.text }))
    }
  }
}
