XML Bibles
==========

Drop XML Bible files in this folder (or any folder under `source/`). Each XML
file that contains a whole Bible becomes **its own version** in the app, so a
folder of twenty XML files gives twenty versions.

Supported layouts (detected automatically):

  * Zefania XML and look-alikes:  <XMLBIBLE> <BIBLEBOOK bnumber bname> <CHAPTER cnumber> <VERS vnumber>
  * simple book / chapter / verse XML (OpenSong, Beblia, ...): the element and
    attribute names are guessed
  * OSIS (container or milestone verses; notes, italics, poetry lines, headings)

Books are identified by name or number (1-66), so e.g. `bname="1 Samuel"` and
`bnumber="9"` both work.

1. Check a file before building:

       make inspect FILE="source/xml/21st Century KJV.xml"

   It prints the format, every book found with chapter/verse counts, any problem,
   and a sample verse.

2. Name the version (optional but recommended). Put a small file next to the XML,
   with the same name and a `.yaml` extension, e.g. `21st Century KJV.yaml`:

       id: kj21
       abbreviation: KJ21
       name: 21st Century King James Version
       copyright: "Copyright ..."
       language: en
       layout: verse-per-line     # or: flow
       smart_quotes: true

   Without it the abbreviation comes from the name inside the file (for example
   ENGLISHK21) and the name from the file name.

3. Build and run:

       make app-data
       cd apps/mobile && flutter run

Options
-------
  * `layout`: most plain XML Bibles carry no paragraph information. By default
    each verse is shown on its own line (the usual KJV style). `flow` runs the
    verses together as one paragraph per chapter.
  * `smart_quotes`: old plain-text Bibles use `like this' and `--`. With this on
    (the default) they become curly single quotes and em dashes. Straight double
    quotes are left alone, because they can open in one verse and close in another.

If a file is rejected ("no Bible books found") or books are missing, run
`make inspect` and send me the first 30 lines of the file.
