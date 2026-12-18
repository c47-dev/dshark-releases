# DSHark

Keep one conversation with your personal assistant, even when the work spans several projects. Talk to the **Chief** in Chat. Give an ongoing project its own instructions, working folder and tools, then return to Chat for the result.

[Browse releases and downloads](https://github.com/c47-dev/dshark-releases/releases)

## Choose your download

Open a published release and use its **Download** table. macOS packages support Apple Silicon (ARM64); Intel Macs are not supported. On Windows or Linux, match the installer to your operating system and architecture. The table lists the packages available for that release.

If the Releases page is empty, a public download has yet to be published. When a release includes `SHA256SUMS.txt`, you can compare the checksum of your installer against its entry.

## Already using DSHark?

In versions with instance updates, open **Settings & Profile → Help & About → Check for updates**. Web and desktop both check the DSHark instance you are connected to. When a newer release is available, an authorized owner can confirm installation. Other people sharing that instance will use the updated version too.

## 中文

在 **Chat** 跟 Chief 延續同一段對話，把需要長期跟進的工作放進 **Projects**。每個項目都可以有自己的指示、工作資料夾和工具；回到 Chat 就能接續討論結果。

前往 **Releases**，在版本頁的下載表選擇適合你電腦的安裝檔。macOS 安裝包只支援 Apple Silicon (ARM64)，不支援 Intel Mac。若版本頁尚未列出發行版本，即代表公開下載仍未推出。

使用支援實例更新的版本時，可在「設定與個人資料 → 說明與關於」檢查更新。Web 和桌面版都會檢查目前連接的 DSHark 實例；有新版時，由獲授權的擁有人確認安裝。

DSHark is an independent project built on DeepSeek Harness. This repository hosts public distribution material. The development repository is private.

## Release channels

Beta packages use the final package version. The Beta update channel uses an immutable prerelease tag such as `v0.0.12-beta.2`. The existing **Publish verified DSHark candidate** workflow publishes the selected build to Beta with `channel: beta`. Beta publication leaves the stable update feed untouched. Stable publication promotes verified installer bytes and the same container digest without recompiling or rebuilding. Only reviewed distribution artifacts and synthetic test results are published; the development repository remains private.

A same-version hotfix is published under a distinct immutable `vX.Y.Z-hotfix.<build-run>` preview tag. It is a manual download; it never replaces the original stable assets or changes the stable auto-update feed.

## Publishing release notes

Beta and Stable use the reviewed product notes from the same verified candidate.
Before admission, compare the notes with the changes since the last stable release.
Include each PR, direct changes, upgrade steps and any compatibility or access changes.
Describe features as they work in this candidate, including reversals of earlier Betas.

Use the heading `# DSHark X.Y.Z`, followed by `## What's new`, an English summary
and one section per change. Use **### Title · PR `#123`** or **### Title · Direct change**.
End the file with the exact candidate marker, for example
`<!-- candidate: 1.2.3-beta.2 -->`. Refresh the text and marker for every new Beta.
Preflight checks the marker and heading format. Reviewers check the actual scope.

The publication workflow checks the four installer links and the checksum link,
removes the marker and verifies the draft description before publishing. A Beta
adds its build number and points downloads to its own prerelease. Stable uses
the same product text and its stable download links. A Beta never changes Latest.
Run verification first and publish from the same workflow revision as the build.
