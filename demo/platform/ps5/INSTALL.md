# Headlights on your PS5

You need your PS5 with nexHEN, kstuff and ShadowMountPlus, a computer, and the folder **PPSA99280** (about 150 MB). Never rename that folder or anything in it.

## Before you start

1. **Stay signed out of PSN** and do not install system updates.
2. **Keep the console fully on.** Rest mode undoes the jailbreak or leaves it half working. nexHEN has a switch that helps: *Settings > ★ nexHEN Toolbox > Configuration > System > Turn Off Instead of Rest Mode*.
3. Start the jailbreak, kstuff, ShadowMountPlus and nexHEN the way you always do. You need all of them again after every restart. For firmware 14.42 use the newest ShadowMountPlus, and in kstuff 1.06 the file named **kstuff-14xx.elf**. A small message **ShadowMount+** tells you it is running.

## Way 1: a USB stick (easiest)

1. On the stick, make a folder named **homebrew** and copy the whole folder **PPSA99280** into it. The stick should be formatted as exFAT.

        homebrew
           PPSA99280
              eboot.bin
              assets, sce_module, sce_sys ...

   If you were given **Headlights-PS5.zip**, unpack it: the folder **homebrew** inside goes to the top of the stick.

2. Eject the stick on the computer, then plug it into the PS5.
3. Wait up to a minute. You will see **Installing: Headlights** and then **Installed: Headlights**, and the game is on the home screen (or in *Game Library > Installed*).
4. Start it. It runs from the stick, so leave the stick in while you play.

Want it on the console itself? The start message of ShadowMountPlus shows an address like `http://192.168.1.20:10101`. Open it on your phone or computer, go to **Installation**, pick the folder on the stick and copy it to the console. Take the stick out afterwards: two copies of the same game confuse the console.

## Way 2: over your home network

1. On the PS5, look up its address: *Settings > Network > Connection Status > View Connection Status*, the line **IPv4 Address**.
2. On the computer, install [FileZilla](https://filezilla-project.org) (free). Fill in **Host**: that address, **Port**: `2121`, leave name and password empty, and press *Quickconnect*. nexHEN answers there by itself.
3. In the menu choose *Transfer > Transfer type > Binary*. This matters: otherwise the console refuses some of the files.
4. On the right side open `/data/homebrew` (make that folder if it is missing) and drag **PPSA99280** into it. It is about 900 files, so give it a few minutes, until *Queued files* is empty. *Failed transfers* must be empty too.
5. Wait up to a minute for **Installed: Headlights**.

## What you should see

1. The Headlights picture while the console opens the game.
2. The same picture with a list of 13 short lines at the top. That is the game checking the console: all should be green except the last one, **loading the game**. The line at the bottom shows how far it is. We expect about ten seconds.
3. The title. Press **CROSS** and play.

## The test page

Start the game, then hold **L1 and R1** until a page with a turning man appears. It shows whether everything works: move the sticks, press the buttons, listen for a tone on the left and then on the right (**SQUARE** and **CIRCLE** play them again), pull **L2** and **R2** to feel the rumble. **CROSS** starts the game. Before that, **LEFT and RIGHT** choose how good it should look: if it runs smoothly for you, try *high* and tell us whether it still does.

If the game did not get through loading last time, it opens this page by itself.

## If something goes wrong

| What happens | What to do |
|---|---|
| **No icon on the home screen** | Look in *Game Library > Installed*. Is the folder really `homebrew/PPSA99280/eboot.bin`, not one folder deeper? Is ShadowMountPlus running? **kstuff not found** means kstuff has to be started. **Duplicate PPSA99280 ignored** means there is a second copy: remove one. |
| **"Can't start the game or app", CE-107750-0** | The console may not open the files. In FileZilla, right-click the folder **PPSA99280**, *File permissions*, enter `777`, tick *Recurse into subdirectories*, OK. Then try again. Or use the USB stick. |
| **Another CE- code, or straight back to the home screen** | Write down the code. Close the message, start the game once more and let it: it now shows what went wrong. Take a photo. |
| **HEADLIGHTS ran into a problem** | Take a photo of the page, then press CROSS. If it says that files are missing, close the game and copy the whole folder again. |
| **The starting page stays for more than a minute** | Take a photo: the last line with yellow in it says where it stopped. Close the game (below) and start it again. |
| **Black screen from the beginning** | Wait half a minute, a message may appear in the corner. Then close the game, start it again, and see whether a page with text comes up. |
| **No sound** | Try the test page. If the tones are missing there too, check the TV and *Settings > Sound > Audio Output*. |
| **The controller does nothing** | Press its PS button once. It may connect late. |
| **It stutters or looks wrong** | Tell us what you were doing. *nexHEN Toolbox > Configuration > Game Overlay* can show the frame rate (FPS): a photo with that number helps a lot. |

**To close the game properly:** press the PS button, go to the game's icon on the home screen, press **OPTIONS**, choose *Close Game*. If the console got confused, restart it and start the jailbreak again. That solves most things.

## The log: please send this file

The game writes down everything it does. After a problem, please send, together with your photo:

* **`/data/headlights.log`**, the last start
* **`/data/headlights-before.log`**, the start before that one

You get them with FileZilla, as in way 2: open `/data` on the right side and drag them to your computer. Without a network: put a USB stick in, open the test page and press **TRIANGLE**. The page tells you where it put the file. If it finds no stick, switch on *nexHEN Toolbox > Configuration > System > Mount USB and External Drives* and try again.

Nothing there? Then the game never got going at all. In that case send `/data/shadowmount/debug.log` and the folder `/data/nexHEN/logs`.

## A new version, or away with it

* **New version:** close the game, delete the old **PPSA99280** folder, then copy the new one the same way. The console keeps the old icon until you delete the game from the home screen first.
* **Remove it:** delete the game on the home screen and the folder **PPSA99280** from the stick or from `/data/homebrew`.

---

Checked against the makers' own pages: [nexHEN](https://github.com/ItsJokerZz/nexHEN), [ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus), [kstuff](https://github.com/EchoStretch/kstuff-ng).
