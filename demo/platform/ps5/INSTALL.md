# Headlights on your PS5

You need your PS5 with nexHEN, kstuff and ShadowMountPlus, a computer, and the file **Headlights-PS5.zip**. Inside it is a folder named **PPSA99280** (about 340 MB): that is the game. Never rename that folder or anything in it.

## Before you start

1. **Stay signed out of PSN** and do not install system updates.
2. **Keep the console fully on.** Rest mode undoes the jailbreak or leaves it half working. nexHEN has a switch that helps: *Settings > ★ nexHEN Toolbox > Configuration > System > Turn Off Instead of Rest Mode*.
3. Start the jailbreak, kstuff, ShadowMountPlus and nexHEN the way you always do. You need all of them again after every restart. For firmware 14.42 use the newest ShadowMountPlus, and in kstuff 1.06 the file named **kstuff-14xx.elf**. A small message **ShadowMount+** tells you it is running.

## Way 1: a USB stick (easiest)

1. Unpack **Headlights-PS5.zip** on the computer. Windows: right-click it, *Extract All*. Mac: double-click it.
2. Open what came out of it and drag the folder **homebrew** onto the stick: that folder itself, not the one around it. Any normal stick with 1 GB of free space will do, as long as it is formatted as *exFAT* or *FAT32*. New ones usually are; the PS5 cannot read *NTFS*. This is how it must look on the stick:

        homebrew
           PPSA99280
              eboot.bin
              assets, sce_module, sce_sys ...

3. Eject the stick on the computer, then plug it into the PS5.
4. Wait up to a minute. In the corner you will see **Installing: Headlights** and then **Installed: Headlights** (in the language of your console), and the game is on the home screen or in *Game Library > Installed*.
5. Start it. It runs from the stick, so leave the stick in while you play.

Want it on the console itself? The start message of ShadowMountPlus shows an address like `http://192.168.1.20:10101`. Open it on your phone or computer, go to **Installation**, pick the folder on the stick and copy it to the console. Take the stick out afterwards: two copies of the same game confuse the console.

## Way 2: over your home network

1. Unpack the zip on the computer, as in way 1.
2. On the PS5, look up its address: *Settings > Network > Connection Status > View Connection Status*, the line **IPv4 Address**.
3. On the computer, install [FileZilla](https://filezilla-project.org) (free). Fill in **Host**: that address, **Port**: `2121`, leave name and password empty, and press *Quickconnect*. nexHEN answers there by itself.
4. In the menu choose *Transfer > Transfer type > Binary*. This matters: otherwise the console refuses some of the files.
5. On the right side open `/data/homebrew` (make that folder if it is missing) and drag **PPSA99280** into it. It is about 2800 files, so give it a quarter of an hour, until *Queued files* is empty. *Failed transfers* must be empty too.
6. Wait up to a minute for **Installed: Headlights**.

## What you should see

1. The Headlights picture while the console opens the game.
2. The first time, the same picture with a list of 14 short lines at the top. That is the game checking your console: one after the other they turn green. The last two take longest. The line at the bottom shows how far it is; we expect 10 to 30 seconds. From the second time on you only see the picture and the line.
3. The title. Press **CROSS** and play.

## Two players

For **Versus** in the main menu.

1. Switch on the second controller with its PS button. A controller this console does not know yet first needs its USB cable: plug it in and press the PS button.
2. The console asks who is using it. Choose **another user, not yours**: with the same user, both controllers would move the same fighter. If there is no second user, choose *Add User* there: your friend can play as a guest or get a user without PSN.
3. That is all. The game notices the second controller by itself, also in the middle of the game. Normally the one who started the game is player one.

Each of you picks a fighter, then player one picks the place and the time of day with the arrows. **OPTIONS** stops the fight for both: there you can change fighters or the place, and *Settings* has the blood, the effects, the light, the subtitles and the vibration.

To check the controllers, open the test page: the line *controllers* must say **2 signed in, 2 connected**, and the picture of the controller follows whoever presses something.

## The test page

Press **CROSS** on the game's icon, then right away hold **L1 and R1** until a page with a turning man appears. It shows whether everything works: move the sticks, press the buttons, listen for a tone on the left and then on the right (**SQUARE** and **CIRCLE** play them again), pull **L2** and **R2** to feel the rumble. **CROSS** starts the game.

Before that, **LEFT and RIGHT** choose how good the picture is: *light*, *low*, *normal* or *high*. The game remembers it. If *normal* runs smoothly for you, try *high* and tell us whether it still does.

If the game stopped before it was fully loaded, the next start opens this page by itself. **OPTIONS** then shows what it wrote down before it stopped.

## If something goes wrong

| What happens | What to do |
|---|---|
| **No icon on the home screen** | Look in *Game Library > Installed*. Is the folder really `homebrew/PPSA99280/eboot.bin`, not one folder deeper? Is ShadowMountPlus running? **kstuff not found** means kstuff has to be started. **Duplicate PPSA99280 ignored** means there is a second copy: remove one. |
| **"Can't start the game or app", CE-107750-0** | The console may not open the files. In FileZilla, right-click the folder **PPSA99280**, *File permissions*, enter `777`, tick *Recurse into subdirectories*, OK. Then try again. Or use the USB stick. |
| **Another CE- code, "Game PPSA99280 crashed", "Error in game PPSA99280", or straight back to the home screen** | Take a photo of the message. Close it and start the game once more: it now shows by itself what went wrong. Take a photo of that page too. |
| **A black page with the title HEADLIGHTS ran into a problem** | Read the white text under the title, it says what to do. Take a photo of the page. Its last line names the file to send and the button to press. |
| **The starting page stays for more than a minute** | Take a photo: the line that is still yellow says where it stopped. Close the game (below) and start it again. |
| **Black screen** | Wait half a minute: the game looks at its own picture and tells you if something is wrong. If nothing comes, close it, start it again, and right away hold **L2 and R2** until a black page with white text appears. Take a photo of it and press **CROSS**: the game now tries its *light* picture. Please send the log too (below), also if no page came. |
| **No sound** | Try the test page. If the tones are missing there too, check the TV and *Settings > Sound > Audio Output*. |
| **The controller does nothing** | Press its PS button once. It may connect late. |
| **It is not smooth** | Play on for a minute. If it is far too slow, a message in the corner says so, and the next start uses the *light* picture by itself. You can also choose *light* on the test page at any time. Press **OPTIONS** during the fight: the pause page shows how many pictures a second it reaches. A photo of that helps a lot. |
| **Something looks wrong** | Take a photo and tell us what you were doing. |

**To close the game properly:** press the PS button, go to the game's icon on the home screen, press **OPTIONS**, choose *Close Game*. If the console got confused, restart it and start the jailbreak again. That solves most things.

## The log: please send this file

The game writes down everything it does. After a problem, please send, together with your photo:

* **`/data/headlights.log`**, the last start
* **`/data/headlights-before.log`**, the start before that one

You get them with FileZilla, as in way 2: open `/data` on the right side and drag them to your computer. Without a network: put a USB stick in, open the test page and press **TRIANGLE**. The page tells you where it put the file. If it finds no stick, switch on *nexHEN Toolbox > Configuration > System > Mount USB and External Drives* and try again.

They are not there? Then the game never got going, or the console did not let it write there. Please send `/data/shadowmount/debug.log` and the folder `/data/nexHEN/logs` instead, and your photo.

## A new version, or away with it

* **New version:** close the game and any error message, delete the old **PPSA99280** folder, then copy the new one the same way. The console keeps the old icon until you delete the game from the home screen first.
* **Remove it:** first delete the folder **PPSA99280** from the stick or from `/data/homebrew`, then the game on the home screen.

---

Checked against the makers' own pages: [nexHEN](https://github.com/ItsJokerZz/nexHEN), [ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus), [kstuff](https://github.com/EchoStretch/kstuff-ng).
