# Tripo to VRChat FBX (Blender script)

Blender 内の Tripo リグ付きモデルを、Unity/VRChat の Humanoid で認識されるボーン名に変換し、VRChat 推奨設定で FBX をエクスポートするスクリプトです。

## 使い方

1. Blender で Tripo から読み込んだリグ付きモデルを開く。
2. **アーマチュアを選択**した状態で、次のいずれかで実行する。
   - **Scripting ワークスペース**: このフォルダの `tripo_to_vrchat_fbx.py` を開き、「Run Script」で実行（ファイル保存ダイアログが開きます）。
   - **検索 (F3)**: スクリプトを一度実行して登録したあと、「Tripo to VRChat FBX」または「Dump Armature Bone Names」で検索して実行。
   - **メニュー**: File > Export > Tripo to VRChat FBX（登録後）。
3. 出力された FBX を Unity にインポートし、Rig を **Humanoid** に設定して Configure / Automap で確認。

## 機能

- **Tripo to VRChat FBX**: 選択アーマチュアのボーン名を Unity Humanoid 用にリネームし、VRChat 推奨設定で FBX をエクスポート。オプションでアーマチュアの Rest X 回転 90° を適用。
- **Remove Root Bone (Hips as root)**: ルート直下の「Root」「root」「Bip001」「Armature」「Rig」などのボーンを削除し、その子の **Hips** をアーマチュアのルートにします。VRChat SDK で「Hips が全ヒューマノイドの祖先でない」といった警告が出る場合に有効です（デフォルトでオン）。
- **Dump Armature Bone Names**: 選択アーマチュアの全ボーン名をシステムコンソールに出力。マッピングを追加するときに現在のボーン名を確認するために使う。

## カスタムマッピング

Tripo のボーン名がデフォルトのマッピングに含まれていない場合は、次のいずれかで対応できます。

1. **bone_mapping.json**: `tripo_to_vrchat_fbx.py` と同じフォルダに `bone_mapping.json` を置く。形式は `{"ソースのボーン名": "Unityのボーン名", ...}`。キーは大文字小文字を無視してマッチします。`bone_mapping.json.example` をリネームして編集するとよいです。
2. **スクリプト内の辞書**: `tripo_to_vrchat_fbx.py` の `DEFAULT_BONE_MAPPING` にエントリを追加する。

まず「Dump Armature Bone Names」で現在のボーン名を確認し、必要なエントリを JSON または辞書に追加してください。

## 向き・テクスチャ

- **.blend を Unity に直接読ませる場合**: 回転系の処理は**デフォルトでオフ**です。ボーン名リネームと **Root ボーン削除（Hips をルートにする）** のみ行い、FBX をエクスポートします。
- **向き（立たせる・正面）**: FBX のみで Unity に読ませて向きが合わない場合は、「Apply Rest X 90°」「Face Forward in Unity (Y +90°)」をオンにすると Edit モードでボーンとメッシュを回転してからエクスポートします（.blend は変更されます）。
- **テクスチャ**: デフォルトで FBX にテクスチャを埋め込みます（`path_mode=COPY`, `embed_textures=True`）。Blender のマテリアルで **Image Texture ノードを Principled BSDF に接続**している必要があります。

## VRChat SDK でよく出るエラー・警告と対処

Build Control Panel（VRChat SDK > Show Control Panel > Builder）の **Validations** タブに表示される主なものと対処です。

| メッセージ・状況 | 対処 |
|------------------|------|
| **Humanoid avatar must have head, hands and feet bones mapped** | FBX の Rig を Humanoid にし、Configure で Head / 両手 / 両足がマッピングされているか確認。本スクリプトでボーン名を Unity 用にリネーム済みなら Automap で入るはず。 |
| **Spine hierarchy missing elements**（Pelvis, Spine, Chest, Neck, Shoulders） | 上記と同じく Configure で Body まわりをすべてマッピング。空きスロットがあれば該当ボーンを割り当てる。 |
| **Spine hierarchy incorrect. Parent of both Shoulders and Neck must be Chest** | リグの階層の問題。Blender でアーマチュアを開き、Chest の直下に Neck と LeftShoulder / RightShoulder があるように親子を修正してから FBX を再エクスポート。 |
| **LowerArm is not first child of UpperArm**（腕・脚の階層） | Unity で「アバターの Prefab を Unpack」し、Armature 内で UpperArm の「最初の子」が LowerArm、その最初の子が Hand になるよう、Blender でボーンの並び順・親子を直してから再エクスポート。 |
| **This avatar has a split hierarchy (Hips bone is not the ancestor of all humanoid bones)** | ルートに Root などのボーンがあり、Hips が最上位でない場合。スクリプトの **Remove Root Bone (Hips as root)** をオンにして再エクスポートする。 |
| **Thumb, Index, Middle finger bones are not mapped** | Full-Body IK や手のジェスチャーに必要。指ボーンがあるリグなら Configure で指スロットに割り当て。指がないリグなら警告を無視するか、Blender で指ボーンを追加。 |
| **VRCAvatarDescriptor がない / Animator がない** | アバターのルートオブジェクトに Animator と VRC Avatar Descriptor を付ける。View Position や Lip Sync を設定。 |
| **ポリゴン数・マテリアル数超過** | Quest 用は制限が厳しい。Blender で減面・マテリアル統合する。PC のみなら制限は緩い。 |

具体的なエラー・警告の**全文**が分かれば、それに合わせた対処を案内できます。Validations に表示されている文をそのままコピーして教えてください。

## 注意

- VRChat は「Chest の直下に Neck と両肩」などの階層を要求します。リネームだけでは階層は変わりません。Tripo のリグがその階層になっていればそのまま使えます。Unity で「Spine hierarchy incorrect」と出る場合は、Blender でアーマチュアの親子関係を手動で修正してから再度エクスポートしてください。
