# ImportDNG

GIMP 3 で Adobe DNG (`.dng`) を **ファイル > 開く** から読み込むプラグインです。LibRaw（rawpy）でデモザイクし、16-bit sRGB 画像として開きます。

Windows 向けです。GIMP 同梱の Python は MinGW 製のため、公式 rawpy wheel はプラグインプロセス内では使えません。MSVC 版の埋め込み CPython を同梱し、そこでデコードします。

License: [MIT](LICENSE). Third-party notices: [THIRD_PARTY.md](THIRD_PARTY.md).

[日本語](#日本語) · [English](#english)

---

## 日本語

### 要件

- Windows 10 / 11（64-bit）
- [GIMP 3](https://www.gimp.org/)（確認環境: GIMP 3.2.x）
- インターネット接続（初回のみ。CPython ランタイムと rawpy / numpy の取得に使用）
- `scripts\vendor-deps.ps1` を実行できる Python 3（wheel のダウンロード用。システムに入っている `python` で可）
- PowerShell の実行ポリシーでローカルスクリプトを実行できること

GIMP 本体や Program Files 以下は変更しません。インストール先はユーザープラグインフォルダです。

```
%APPDATA%\GIMP\<GIMPのバージョン>\plug-ins\file-dng\
```

GIMP 3.2 なら `%APPDATA%\GIMP\3.2\plug-ins\file-dng\` です。

### インストール

1. このリポジトリをクローンします。

   ```powershell
   git clone https://github.com/pond41jp/ImportDNG.git
   cd ImportDNG
   ```

2. 依存ファイル（埋め込み CPython、rawpy、numpy）を取得します。

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\vendor-deps.ps1
   ```

3. GIMP のユーザープラグインフォルダへコピーします。GIMP は終了しておいてください。

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
   ```

   スクリプトは `%APPDATA%\GIMP\` 以下の 3.x フォルダを検出し、それぞれにインストールします。

4. GIMP を起動します。すでに起動していた場合は **完全に終了してから** 起動し直してください。

手動で入れる場合は、`plug-ins\file-dng\` フォルダごと次の場所へコピーします。フォルダ名と `file-dng.py` の名前は一致させてください。

```
%APPDATA%\GIMP\3.2\plug-ins\file-dng\file-dng.py
```

### 使い方

1. GIMP を起動します。
2. **ファイル > 開く** で `.dng` を選びます。
3. 画像が 16-bit RGB（カメラホワイトバランス、sRGB）で開きます。

開くダイアログのファイル種類で **Digital Negative** を指定しても同じローダーを使えます。

現像パラメータ（露出、ホワイトバランスなど）のダイアログはありません。v1 はカメラ WB・16-bit sRGB の固定現像です。DNG の書き出しもありません。

### 注意点

- **darktable / RawTherapee 連携との関係**  
  GIMP の「RAW 画像の取り込み」が darktable になっていると、DNG がそちらへ送られ、Windows では `(NULL) プラグインは画像を開けられません` になることがあります。このプラグインは DNG を通常のファイルローダーとして登録し、その経路より優先します。まだ darktable が選ばれる場合は、開くダイアログでファイル種類を **Digital Negative** にしてください。
- **JPEG XL 圧縮 DNG**  
  一部のスマートフォン ProRAW / DNG は JPEG XL 圧縮です。この LibRaw では開けず、エラーメッセージにその旨が出ます。
- **対応範囲**  
  対象は `.dng` のみです。CR2、NEF、ARW などの他 RAW は扱いません。
- **再起動**  
  インストールや更新のあとは GIMP の再起動が必要です。
- **サイズ**  
  `vendor-deps.ps1` は埋め込み Python と numpy を取得するため、プラグインフォルダは数十 MB になります。これらのバイナリは Git には含めていません。
- **改変しないもの**  
  `C:\Program Files\GIMP 3` は変更しません。

### ライセンス

このリポジトリのソースコードは [MIT License](LICENSE) です。自由に利用・改変・再配布できます。

使っているライブラリはいずれも MIT と両立します。

- **rawpy**: MIT
- **LibRaw**（rawpy の wheel に含まれる）: LGPL-2.1 または CDDL-1.0（公式 wheel は GPL のデモザイクパックを含まない）
- **NumPy**: BSD-3-Clause
- **埋め込み CPython**: PSF License
- **libgimp**（GIMP 3 プラグイン API）: LGPLv3+。GIMP 公式の LICENSE では、libgimp / PDB 経由のプラグインは GPL 本体との「単なる集合」であり、プラグイン側を GPL にする必要はない、としています。

`vendor-deps.ps1` で取得するバイナリはそれぞれの元ライセンスのままです。詳細は [THIRD_PARTY.md](THIRD_PARTY.md) を参照してください。

---

## English

GIMP 3 plug-in that opens Adobe DNG (`.dng`) files from **File > Open**. It demosaics with LibRaw (rawpy) and loads a 16-bit sRGB image.

Windows only. GIMP’s bundled Python is MinGW-built, so official rawpy wheels cannot be imported in-process. Decoding runs in a bundled MSVC embeddable CPython.

### Requirements

- Windows 10 / 11 (64-bit)
- [GIMP 3](https://www.gimp.org/) (tested with GIMP 3.2.x)
- Internet access on first setup (embeddable CPython, rawpy, and numpy)
- A system Python 3 able to run `scripts\vendor-deps.ps1` (used only to download wheels)
- Permission to run local PowerShell scripts

The GIMP install tree is not modified. Files go to the user plug-ins folder:

```
%APPDATA%\GIMP\<GIMP-version>\plug-ins\file-dng\
```

For GIMP 3.2 that is `%APPDATA%\GIMP\3.2\plug-ins\file-dng\`.

### Installation

1. Clone this repository.

   ```powershell
   git clone https://github.com/pond41jp/ImportDNG.git
   cd ImportDNG
   ```

2. Fetch the embedded CPython runtime and the rawpy / numpy wheels.

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\vendor-deps.ps1
   ```

3. Copy the plug-in into GIMP’s user plug-ins folder. Quit GIMP first.

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
   ```

   The script detects GIMP 3.x folders under `%APPDATA%\GIMP\` and installs into each.

4. Start GIMP. If it was already running, **quit completely** and start it again.

To install by hand, copy the whole `plug-ins\file-dng\` directory so the folder name matches `file-dng.py`:

```
%APPDATA%\GIMP\3.2\plug-ins\file-dng\file-dng.py
```

### Usage

1. Start GIMP.
2. Choose **File > Open** and select a `.dng` file.
3. The image opens as 16-bit RGB (camera white balance, sRGB).

You can also pick **Digital Negative** as the file type in the Open dialog.

There is no develop UI (exposure, white balance sliders, and so on). v1 always uses camera WB and 16-bit sRGB. Export to DNG is not included.

### Notes

- **darktable / RawTherapee**  
  If GIMP’s Raw Image Importer is set to darktable, DNG files may be sent there instead. On Windows that path often fails with `(NULL) plug-in could not open the image`. This plug-in registers as a normal DNG file loader with higher priority. If darktable still wins, set the Open dialog file type to **Digital Negative**.
- **JPEG XL DNGs**  
  Some phone ProRAW / DNG files use JPEG XL compression. This LibRaw build cannot open them; the error message says so.
- **Scope**  
  Only `.dng` is supported. Other RAW types (CR2, NEF, ARW, …) are out of scope.
- **Restart**  
  Restart GIMP after install or update.
- **Size**  
  `vendor-deps.ps1` downloads embeddable Python and numpy, so the plug-in folder is tens of MB. Those binaries are not stored in Git.
- **Install location**  
  Nothing under `C:\Program Files\GIMP 3` is modified.

### License

This repository’s source is the [MIT License](LICENSE).

All libraries we use are MIT-compatible:

- **rawpy**: MIT
- **LibRaw** (bundled in rawpy wheels): LGPL-2.1 or CDDL-1.0 (official wheels omit the GPL demosaic packs)
- **NumPy**: BSD-3-Clause
- **Embeddable CPython**: PSF License
- **libgimp** (GIMP 3 plug-in API): LGPLv3+. GIMP’s LICENSE treats plug-ins that talk to GIMP through libgimp/PDB as mere aggregation, so they do not have to be GPL.

Binaries fetched by `vendor-deps.ps1` keep their own licenses. See [THIRD_PARTY.md](THIRD_PARTY.md).
