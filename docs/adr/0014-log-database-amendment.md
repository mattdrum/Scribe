# ADR 0014 amendment · owner-only notes and duplicate filing

**Status** Proposed addition to §§3.3 and 3.5 of the separately stacked [ADR 0014 draft](https://github.com/mattdrum/Scribe/blob/e589cf100d679d8b7410a7dc258de08f4be7ab8c/docs/adr/0014-log-database.md). The following lines can be applied to that draft when the stacks meet.

**§3.3 companion table.** Store private note text in an owner-only table keyed to the local exchange occurrence, with an optional foreign key to the local QSO row. Keep it outside slot 175, `qso_extra`, ADIF `COMMENT` and `APP_*`, wire blobs, indexes shared with public content, and every field used for `qso_uid`. Only an explicitly flagged owner-only backup may include the private table. [Leak test and backup boundary](../research/exchanges/ACCEPTANCE.md#private-note-leak-test)

**§3.5 confirmation.** With the same `qso_uid`, skip the duplicate insert. Display the two *occurrences* in history and compare the incoming candidate with the existing log row. Offer Already logged or explicit Update on that row. Keep each occurrence and its private note under its own local key even if both point to one QSO. A difference in note text cannot produce a second QSO row. [Client filing decision](proposed-exchange-client.md#4-when-does-log-become-available-and-who-can-file)
