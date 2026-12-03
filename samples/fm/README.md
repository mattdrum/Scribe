# Receive a QSL card from audio

1. On the receiving device, open the [SCRIBE website](https://mattdrum.github.io/Scribe/) or the installed app. In an installed app, enter a callsign first. Choose **Listen** and allow microphone access.
2. On a second device, play the [bench recording](minimal-qsl-TEST.wav) near the receiving microphone. It lasts 2.88 seconds. The transmitting callsign in this recording is TEST/P.
3. Choose **Open received bulletin** and save the card. The [original QSL](../starter/templates/minimal-l/minimal-l.ref.sbrd) is 102 bytes. Its SHA-256 is `660a67d29c9c0be306f03b3d432292c6545c000d8a1e459f4d8149dce2fb88c5`.
4. To test over handhelds, open the original card on the sending device and generate a fresh transmission with your own callsign. Follow the [two-radio setup](../../app/fm-browser/README.md).

The recording came from the browser's **Play bulletin** control, using mode 16, two frames, zero parity, and a 0.36-second lead-in. The native receiver recovered the source document and the portable callsign suffix.
