# Easy Read Bible: licence and copyright notice

Matthew 10:8

**Status: work in progress. Not yet released or licensed for distribution.**

This project, the Easy Read Bible, is a Bible reading and publishing toolkit (a PDF generator, a data builder, and apps for Android, macOS and Linux). It is under active development and the priority for now is to get a working product.

## Bible texts

This project can read Bible texts in USFM/SFM and XML formats (for example LEB, NRSV, NKJV, KJV21 and others). **Every Bible translation has its own copyright holder and its own licence terms.** None of those texts are owned by this project and nothing in this repository grants any right to them.

* The licensing and copyright position of each Bible version will be investigated **when the app is complete**, before any public release. This includes whether each text may be bundled in an app, printed, or distributed, what attribution each requires and whether permission or a paid licence is needed.
* Until that review is done, builds that contain real Bible text are for **private development and testing only**. They must not be published, uploaded to an app store, shared publicly or distributed to others.
* Any text that is found not to be cleared will be removed or replaced with a properly licensed or public-domain version before release.
* The sample data that ships with this repository (`tests/fixtures/` and the demo editions in `apps/mobile/assets/editions/`) is made-up dummy text and carries no third-party copyright.

## Dating and scholarship notes

The scholarly dating notes in `data/dating_notes.yaml`, `data/front_matter/` and the in-app "Dating" panels are summarised from the Wikipedia article [Dating the Bible](https://en.wikipedia.org/wiki/Dating_the_Bible), which is available under the [Creative Commons Attribution-ShareAlike 4.0 licence](https://creativecommons.org/licenses/by-sa/4.0/). Attribution is kept in the product. The traditional dates shown beside them were supplied from the [Grace To You Website](https://shop.gty.org/library/questions/QA176).

## Software

The source code in this repository is not yet released under an open-source licence. **All rights are reserved by the project owner for now.** A licence for the code will be chosen before release.

The project depends on third-party software (including Flutter and its packages, ReportLab, pypdf, PyYAML and SQLite), each used under its own licence. Their licence notices will be collected and included with any release.

## Not legal advice

This file is a placeholder that records the intent and the current status. It is not legal advice. Before releasing the app or any file containing Bible text, the licensing of each text should be confirmed with its rights holder and professional advice taken if there is any doubt.

*Last updated: this file will be replaced with the final licence and the per-translation copyright notices when the licensing review is complete.*
