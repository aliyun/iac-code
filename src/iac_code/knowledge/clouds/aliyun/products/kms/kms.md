# 密钥管理服务 KMS（原生 ROS 资源参考）

本页路径：`knowledge://clouds/aliyun/products/kms/kms.md`。覆盖阿里云密钥管理服务 KMS 原生 ROS 资源（密钥、别名、凭据、实例、策略、网络规则）与 `DATASOURCE::KMS` 查询类型的配置、引用、轮换与安全输入。通用模板写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 适用范围与核实边界

- 本页只支撑模板生成与离线校验（`ROSTemplateFormatVersion: 2015-09-01`）；不宣称库存、权限、云端部署或运行时健康已验证。实际实例、地域、密钥策略、权限与部署可用性须另行确认。
- 知识覆盖分层：
  - `ALIYUN::KMS::Key`、`ALIYUN::KMS::Alias`、`ALIYUN::KMS::Secret`：字段约束来自随任务提供的离线官方知识（见文末来源）。
  - `ALIYUN::KMS::Instance`、`ALIYUN::KMS::NetworkRule`：部分字段来自本地映射表 `pipeline/engine/architecture_metas/config.json`（可见条目版本 2024-12-02，部分摘录）；完整属性集使用前必须核对官方 schema。
  - `ALIYUN::KMS::Policy` 与 `DATASOURCE::KMS` 查询类型：仅确认类型存在与官方文档入口，字段未覆盖，使用前必须逐项核对目标官方 schema。
- 规格、用途、保护级别与轮转能力须按实际实例和密钥能力核实；不得凭字段名或 API/SDK 参数名推断 ROS 属性名与层级。

## 查找顺序与工具选择

1. 先读本页；通用模板规则与参数规范见上方 Wiki 链接。
2. 字段未覆盖或需核实时，按以下顺序查本地离线官方数据（路径相对 `src/iac_code` 根）：
   - `tools/cloud/aliyun/ros_validation/data/ros_official_resource_index.json`：资源类型索引与官方文档 URL；先确认类型存在并取得权威来源。
   - `tools/cloud/aliyun/ros_validation/data/ros_resource_value_specs.json`：按类型的取值约束；顶层键含 `resources`（列表，不是字典）、`datasource_ref_type_counts`、`official_evidence_snapshot`、`schema_version`。文件很大，先按类型名定位再截取小窗口，不要整文件读入。
   - `tools/cloud/aliyun/ros_validation/data/ros_association_property_specs.json`：`association_properties` 字典，核实参数 AssociationProperty 取值与 `deprecated` 状态。
   - `pipeline/engine/architecture_metas/config.json`：ROS 与 Terraform 的属性/返回属性映射（含 `Required` 标记与 `Primary` 主属性），用于确认 ROS 属性名与层级；`ROS` 为 null 的条目不是 ROS 属性，不得写入模板。
   路径解析：上述离线数据文件位于 `src/iac_code` 树内，不要假设任务 workspace 根目录存在同名文件。读取前先定位 `src/iac_code` 根目录，用从该根出发的完整路径打开，或先切换到文件所在目录；在 workspace 当前目录直接打开裸文件名会报 `FileNotFoundError`。合并多条 `ls` 的输出时须逐段对应各自目录，避免把数据目录中的文件误判为 workspace 文件。
3. 在线工具 `aliyun_doc_search`、`aliyun_api_doc`（ROS/GetResourceType）仅作补充核实。DNS 解析失败或 “temporarily unavailable” 属临时错误：短暂等待后重试同一调用一次；仍失败则如实报告临时失败并回退本地离线数据，不得据此判定 API 或产品不受支持，不得凭记忆补写未核实取值。
4. 检索范围限定在 `knowledge://` 或 `src/iac_code` 树内；从根目录 `/` 全盘 grep 会触发命令超时（限时 60 秒）且无收益，禁止使用。
5. 任务必需但无法确认的字段，先查目标官方 schema（索引中的官方 URL）；仍无法确认时在交付说明中明确说明，不得猜测取值。

## 资源导航与关系

| 资源类型 | 用途 | 关键关系与核实状态 |
| --- | --- | --- |
| `ALIYUN::KMS::Key` | 创建与管理客户主密钥（CMK） | 可归属已有 KMS 实例（`DKMSInstanceId`）；返回属性 `KeyId`；常用字段已核实 |
| `ALIYUN::KMS::Alias` | 为已存在密钥绑定可读别名 | `KeyId` 指向目标 Key；无 `Fn::GetAtt` 返回属性；已核实 |
| `ALIYUN::KMS::Secret` | 创建与管理凭据 | `EncryptionKeyId` 关联对称密钥；输出仅用 `SecretName`/`Arn` 元数据；常用字段已核实 |
| `ALIYUN::KMS::Instance` | 创建与管理 KMS 实例 | 使用已有实例时不创建该资源，实例 ID 经 Key 的 `DKMSInstanceId` 传入；部分字段已核实（映射摘录） |
| `ALIYUN::KMS::Policy` | 管理 KMS 访问策略 | 字段未覆盖，须查官方 schema |
| `ALIYUN::KMS::NetworkRule` | 管理 KMS 网络访问规则 | 部分字段已核实（映射摘录）；完整约束须查官方 schema |
| `DATASOURCE::KMS::Secret` 等查询类型 | 查询已有 KMS 资源元数据，不创建资源 | 类型名、过滤与返回属性未核实，须查官方 schema |

依赖方向：Alias → Key（`KeyId`），Secret → Key（`EncryptionKeyId`），Key → 已有软件 KMS 实例（`DKMSInstanceId`，来自参数输入或实例引用），数据源 → 已存在凭据。同栈依赖必须通过 `Ref`/`Fn::GetAtt` 显式声明（先 Key，后 Alias/Secret），由 ROS 推导创建顺序；引用无法表达的顺序关系用 `DependsOn` 声明。

## ALIYUN::KMS::Key（密钥）

以下属性均为 `Properties` 顶层平铺属性（本地映射表确认）；`EnableAutomaticRotation` 与 `RotationInterval` 平级，不存在嵌套的轮转配置对象。

| 属性 | 类型/取值 | 约束与启用条件 |
| --- | --- | --- |
| `DKMSInstanceId` | String | 在已有软件 KMS 实例内创建密钥时传入实例 ID，可 `Ref` 无默认值参数。ROS 属性名逐字为 `DKMSInstanceId`，不得用用户参数名或 API/SDK 参数名替代 |
| `KeySpec` | String | 数据加解密对称场景可用 `Aliyun_AES_256`；不得凭记忆扩展枚举，其他规格按实际实例与密钥能力核实 |
| `KeyUsage` | String | 数据加解密取值为 `ENCRYPT/DECRYPT`（含斜杠的单个枚举值，与官方文档逐字一致）。易错：`ENCRYPT_DECRYPT` 等下划线变体未经官方核实，不得使用；其他用途取值查官方 schema |
| `Enable` | Boolean | 是否启用密钥，按用户要求设置 |
| `DeletionProtection` | Boolean | 删除保护开关；属性名逐字为 `DeletionProtection`，不得写成 `EnableDeleteProtection` 等未核实名称 |
| `EnableAutomaticRotation` | Boolean | 自动轮转开关；开启时配置合法 `RotationInterval` |
| `RotationInterval` | 带单位字符串 | 支持 `d`/`h`/`m`/`s` 单位后缀，文档给出 7 至 730 天范围；仅在开启轮转时设置，使用其他单位时按官方 schema 核实。与凭据同名字段的单位约束不同（见 Secret 节） |
| `PendingWindowInDays` | Integer | 计划删除等待窗口，单位为天，范围 7 至 30 |
| `Description` / `Policy` / `ProtectionLevel` | — | 映射表确认存在；取值与结构未核实，使用前查官方 schema |

- 本地映射表将上述属性均标记为可选；必填与条件必填以官方 schema 和任务要求为准。
- 返回属性：`KeyId`（主属性），用 `Fn::GetAtt` 取 `<密钥逻辑ID>.KeyId`，可用于 Outputs。
- 未列出的可选属性写入前须查官方 schema 确认属性名与取值，不臆造、不主动补齐可选默认值。

## ALIYUN::KMS::Alias（别名）

- 必填 Properties：`KeyId`、`AliasName`。
- `AliasName` 必须以 `alias/` 开头，后半段长度 1 至 255 字符。
- 同栈绑定时 `KeyId` 用 `Fn::GetAtt` 引用 Key 资源的 `KeyId` 属性，显式声明对已存在 Key 的依赖；绑定已有密钥时传入已核实的 KeyId。
- 本资源没有 `Fn::GetAtt` 返回属性，不得作为 `Fn::GetAtt` 的取属性目标，也不得在 Outputs 中取其属性。

## ALIYUN::KMS::Secret（凭据）

- 必填 Properties：`SecretName`、`SecretData`、唯一的初始 `VersionId`。
- 普通凭据 `SecretType` 取 `Generic`；文本凭据值 `SecretDataType` 取 `text`。
- `EncryptionKeyId` 关联对称加密密钥；同栈用 `Fn::GetAtt` 引用 Key 的 `KeyId`，显式声明引用依赖。
- 凭据的 `RotationInterval` 是字符串，使用带秒后缀的格式，如 `604800s` 表示 7 天。Key 的同名字段支持多种后缀，配置前分别核对各自的约束。
- `RecoveryWindowInDays` 与 `ForceDeleteWithoutRecovery` 管理删除后恢复行为（可选，按需启用）；取值与组合关系以官方 schema 为准。

安全输入要求：

- `SecretData` 应来自 `NoEcho: true` 且无默认值的参数（`Ref`），不得硬编码凭据明文。
- 栈输出只使用 `SecretName`、`Arn` 等元数据，不得公开凭据值；用作输出的返回属性须与官方资源文档逐项核对。

## ALIYUN::KMS::Instance（实例）

- 用途：创建与管理 KMS 实例。任务使用已有实例时不创建 Instance，改由 Key 的 `DKMSInstanceId` 引用实例 ID。
- `Properties.ProductVersion` 为必填字符串。`Properties.Connection` 为可选对象，指定时须包含 `VpcId`（字符串）、`VSwitchIds`（列表）和 `ZoneIds`（列表）。按需配置购买、续费、容量和日志属性，以当前 ROS schema 为准。
- 返回属性：`InstanceId`（主属性）。
- 摘录不完整；完整属性集、必填项与取值范围使用前逐项核对官方文档 aliyun-kms-instance。

## ALIYUN::KMS::Policy（访问策略）

- 用途：管理 KMS 访问策略；Key 资源另有 `Policy` 属性可内联策略（映射表确认存在，结构未核实）。
- 本页未覆盖其属性字段。使用前查官方文档 aliyun-kms-policy 或本地取值约束文件，确认属性名、必填项与策略 JSON 结构，不得凭记忆填写。

## ALIYUN::KMS::NetworkRule（网络访问规则）

- 用途：管理 KMS 的网络访问规则（如源私网地址限制）。
- 映射表确认属性：`Properties.NetworkRuleName`（必填）、`Properties.SourcePrivateIp`（可选）、`Properties.Description`（可选）。
- 返回属性与完整约束（含 `SourcePrivateIp` 的类型与格式）以官方文档 aliyun-kms-networkrule 逐项核对为准。

## DATASOURCE::KMS 查询类型

- 用途：查询已有 KMS 资源（如密钥、凭据）的元数据，不创建资源；典型用于创建凭据后读取凭据元信息，凭据查询类型如 `DATASOURCE::KMS::Secret`。
- 确切类型名（含单复数）、查询条件属性与返回属性列表未被本页离线来源覆盖。写入模板前先在 `ros_official_resource_index.json` 确认类型存在，再逐项核对官方 ROS 数据源文档；不得凭记忆猜测类型名或字段。
- 查询同栈刚创建的凭据时，数据源须在该凭据创建完成后读取（用 `DependsOn` 或引用依赖保证顺序）。
- 查询输出同样只暴露元数据（如凭据名、ARN），不得暴露凭据值。

## KMS 参数关联属性

通用参数规范见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：所有 Parameters 必须添加 AssociationProperty；库存相关参数（如实例 ID）不设 Default 与 AllowedValues；敏感参数（如凭据值）设 `NoEcho: true`；Label 提供中英文显示名（`en` / `zh-cn`）；参数分组用 `Metadata` 的 `ALIYUN::ROS::Interface.ParameterGroups`。

本地 `ros_association_property_specs.json` 确认的 KMS AssociationProperty 取值（scope ROS，未弃用）：

| 参数用途 | AssociationProperty | component |
| --- | --- | --- |
| KMS 实例 ID | `ALIYUN::KMS::Instance::InstanceId` | `KMSInstanceId` |
| 密钥 ID | `ALIYUN::KMS::Key::KeyId` | `KMSKeyId` |

其他用途的 AssociationProperty 先查该文件或官方 ROS 文档核实，不得猜测取值。

## 典型场景：密钥 + 别名 + 凭据 + 凭据查询

结构步骤（逻辑 ID 与名称以占位符表示，实际以用户指定为准；非完整模板答案）：

1. 参数：实例 ID 参数（String，无默认值）；凭据值参数（`NoEcho: true`，无默认值）。AssociationProperty、Label 与分组按规范页补齐。
2. Key：`DKMSInstanceId` 通过 `Ref` 引用实例 ID 参数；按用户要求设置 `KeySpec`、`KeyUsage`、`Enable`；轮转、删除保护、预删除窗口等可选属性仅在用户要求或条件满足时写入。
3. Alias：`KeyId` 通过 `Fn::GetAtt` 引用 Key 的 `KeyId`，显式依赖已存在的 Key。
4. Secret：`EncryptionKeyId` 通过 `Fn::GetAtt` 引用同一 Key 的 `KeyId`；`SecretData` 通过 `Ref` 引用凭据值参数；`SecretName`、唯一初始 `VersionId`、`SecretType=Generic`、`SecretDataType=text` 按场景要求设置。
5. `DATASOURCE::KMS::Secret`：在凭据创建完成后按凭据名等条件查询；类型名与过滤属性先查官方 schema，核实后替换占位符。
6. 输出：`KeyId` 通过 `Fn::GetAtt` 取 Key 的 `KeyId`；凭据侧仅输出 `SecretName`/`Arn` 元数据，不得输出凭据值；所有输出变量必须定义 Label（见 ros-template.md）。

最短局部示例（占位符需替换，仅示意显式依赖，仅写入场景要求与必填属性）：

```json
{
  "Resources": {
    "<别名逻辑ID>": {
      "Type": "ALIYUN::KMS::Alias",
      "Properties": {
        "AliasName": "alias/<别名后半段>",
        "KeyId": {"Fn::GetAtt": ["<密钥逻辑ID>", "KeyId"]}
      }
    },
    "<凭据逻辑ID>": {
      "Type": "ALIYUN::KMS::Secret",
      "Properties": {
        "SecretName": "<凭据名>",
        "SecretData": {"Ref": "<凭据值参数>"},
        "VersionId": "<唯一初始版本ID>",
        "SecretType": "Generic",
        "SecretDataType": "text",
        "EncryptionKeyId": {"Fn::GetAtt": ["<密钥逻辑ID>", "KeyId"]}
      }
    }
  }
}
```

可验证点：Alias 依赖已存在的 Key；Secret 与加密密钥的引用依赖在模板中显式声明；资源属性与输出（如 `KeyId`、`SecretName`）须与官方 ROS 资源文档逐项核对一致。

## 通用引用与命名约束

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref`/`Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。禁止固化测试题 ID 不代表可以忽略当前用户的命名要求。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法返回属性；不能把参数或伪参数当作被取属性的资源。两条规则分别适用，不得合并为同一组合法目标。
- 属性补齐边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（轮转、删除保护、恢复窗口等）可介绍并说明启用条件，仅在用户要求或条件满足时写入。
- 用户指定的命名及未授权改动的部分必须保留；产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
- 常用嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 场景中的选择不能推广为产品全局限制。

## 易错差异与必要校验

易错差异：

- `KeyUsage` 官方取值为 `ENCRYPT/DECRYPT`（斜杠）；`ENCRYPT_DECRYPT` 下划线变体未经核实，不得使用。
- 实例属性名逐字为 `DKMSInstanceId`；删除保护属性名逐字为 `DeletionProtection`；Key 轮转为平铺属性，不存在嵌套轮转对象；不得凭记忆扩展 `KeySpec` 枚举。
- Key 的 `RotationInterval` 是带单位字符串（d/h/m/s，按天 7 至 730）；Secret 的同名字段使用带秒后缀的字符串，如 `604800s`。
- Key 的 `PendingWindowInDays`（7 至 30 天）与 Secret 的 `RecoveryWindowInDays`/`ForceDeleteWithoutRecovery` 是不同资源的删除恢复字段，不得互相套用。
- Alias 无 `Fn::GetAtt` 返回属性；Key 输出 `KeyId`；Secret 输出只用 `SecretName`/`Arn` 元数据。
- `AliasName` 必须带 `alias/` 前缀，后半段 1 至 255 字符；Secret 的初始 `VersionId` 必须唯一。
- `SecretData` 参数无默认值且 `NoEcho: true`；Outputs 不含凭据明文。

必要校验（离线）：

- 模板 JSON 可解析，`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 必填齐全：Alias 的 `KeyId`/`AliasName`；Secret 的 `SecretName`/`SecretData`/`VersionId`（初始版本唯一）。
- `AliasName` 格式、`PendingWindowInDays` 范围、枚举（`KeySpec`/`KeyUsage`/`SecretType`/`SecretDataType`）与官方文档逐字一致。
- 用户指定逻辑 ID 逐字保留；`Ref` 与 `Fn::GetAtt` 目标分别合法；Alias 未被 `Fn::GetAtt` 取值。
- 依赖显式：Alias 的 `KeyId`、Secret 的 `EncryptionKeyId` 指向已声明 Key 的 `KeyId`；数据源查询同栈凭据时创建顺序有保证。
- 凭据值参数 `NoEcho: true` 且无默认值；用户明确要求无默认值的参数不得带 `Default`，该要求逐参数适用，不推广到未被指定的其他参数；其余参数不自行添加或改动默认值；Outputs 不含 `SecretData`，仅输出元数据。
- 参数 AssociationProperty、Label、分组与 Outputs 的 Label 符合规范页。
- 资源类型、属性名、返回属性与输出（如 `KeyId`、`SecretName`）与官方 ROS 资源文档逐项核对一致。
- 仅完成本地生成与离线校验；云端 ValidateTemplate、部署、权限与库存验证须另行执行，不宣称已通过。

## 官方来源

- 官方 ROS 资源文档（离线官方知识与本地索引确认的 URL）：
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-key
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-alias
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-secret
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-instance
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-policy
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-networkrule
- 离线官方资料：Key、Alias、Secret 的字段约束（随任务提供，对应上述前三个 URL）。
- 本地资源定义：`pipeline/engine/architecture_metas/config.json`（ROS 属性/返回属性映射，可见条目版本 2024-12-02，部分摘录）；`tools/cloud/aliyun/ros_validation/data/` 下的 `ros_official_resource_index.json`、`ros_resource_value_specs.json`、`ros_association_property_specs.json`。
- 通用规范页：knowledge://clouds/aliyun/products/ros/ros-template.md、knowledge://clouds/aliyun/products/ros/template-parameters.md。
- 边界：本页仅覆盖模板生成与离线校验所需知识；未覆盖资源与字段以对应官方 ROS 资源文档为准；库存、权限、部署与运行时健康未验证。
