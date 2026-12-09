# 无影云桌面 ECD ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/ecd/ecd.md`

## 适用范围与来源

- 适用于生成、完善与离线校验阿里云无影云桌面 ECD 的原生 ROS 模板，覆盖 `ALIYUN::ECD::Bundle`（桌面捆绑包/套餐）与 `ALIYUN::ECD::Desktops`（云桌面）的资源关系、输入约束与可引用输出。
- 本页同时覆盖 `ALIYUN::ECD::UserDesktopGroupAddition`（为已有桌面组追加授权普通用户）的资源关系、输入约束与可引用输出，并附完整 ROS JSON 示例，见下文对应资源章节。
- 本页同时覆盖 `ALIYUN::ECD::NetworkPackageAssociation`（把已有互联网访问网络包关联到已有办公网络/工作区）的前置条件、资源引用关系、输入约束与可引用输出，并附完整 ROS JSON 示例，见下文对应资源章节。
- 字段约束依据官方 ROS 资源类型文档及 GetResourceType 属性离线摘要，来源：
  - ALIYUN::ECD::Bundle：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-bundle
  - ALIYUN::ECD::Desktops：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops#concept-7739be1
  - ALIYUN::ECD::UserDesktopGroupAddition：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-userdesktopgroupaddition
  - ALIYUN::ECD::NetworkPackageAssociation：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-networkpackageassociation
- 本页只支撑模板生成与离线校验，不验证规格/镜像库存、账号权限、部署或运行时健康。
- 本页未覆盖的字段、版本差异、摘要中被截断的描述或不确定的列表项结构：生成前查询目标资源官方 schema（ROS GetResourceType）或上述官方页面；无法确认时在交付说明中注明，不得臆造枚举、范围或嵌套结构。

## 导航与查询顺序

共享 Wiki（绝对链接）：

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：常用资源、实例内执行命令（RunCommand/Invocation）、嵌套栈、条件部署（Conditions + Fn::Equals）、常用函数与 Outputs 规范（Label 必填）。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：AssociationProperty、AssociationPropertyMetadata、Label、参数分组。
- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明时先查此页。

查询顺序（先离线、后联网，控制检索开销）：

1. 先读本页与共享 Wiki：常用字段、枚举、范围与条件规则已覆盖，多数任务无需联网检索。
2. 字段未覆盖、摘要截断或版本存疑 → `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`（以工具实际可用为准）。
3. 仍不足 → `aliyun_doc_search`（ROS 传 `category_id=28850`）搜索官方文档，或 `web_fetch` 核对上述官方 URL（依赖网络）。

重试与降级：

- 搜索/抓取报域名解析失败（如 `Temporary failure in name resolution`）表明当前离线：不要反复重试，改用本地知识，并说明未做在线核对。
- 工具明确提示「暂时不可用」（如 API metadata temporarily unavailable）：短暂等待后将同一调用原样重试一次；仍失败则如实报告临时故障，不得据此认定该 API 或资源类型不受支持、字段不存在。
- 环境缺少 `aliyun_api` 工具而无法在线 `ValidateTemplate` 时：完成「必要校验」中的离线检查，并在交付说明中注明未做在线校验。

## 资源关系与最小使用场景

- `ALIYUN::ECD::Bundle` 封装桌面规格、镜像与磁盘配置，可引用输出为 `BundleId`；`ALIYUN::ECD::Desktops` 基于捆绑包创建云桌面。
- 依赖方向：Desktops 的 `Properties.BundleId` 可用 `{"Fn::GetAtt": ["<BundleLogicalId>", "BundleId"]}` 引用同模板中已声明的 Bundle，ROS 依据引用自动建立创建顺序（隐式依赖，无需额外 `DependsOn`）；也可由参数直接提供已有捆绑包 ID。
- Desktops 的 `OfficeSiteId`（工作区 ID）与 `PolicyGroupId`（策略组 ID）必填，须为已有资源的 ID；Bundle 与 Desktops 均不负责创建工作区或策略组。对应资源类型不在本页来源内，需要新建时查询官方 ROS 资源目录确认其类型与必填字段，或由参数提供已有 ID。
- 资源与输出均可按需附加 `Condition`，在 `Conditions` 中用条件表达式（如 `Fn::Equals` 比较参数取值）控制是否创建或输出；这是通用 ROS 能力，具体条件取值由当前任务决定，不构成 ECD 产品限制。
- `ALIYUN::ECD::UserDesktopGroupAddition` 把已有普通用户追加授权到已有桌面组：`DesktopGroupId` 须为已存在的桌面组 ID，可由 String 参数提供，或引用同模板中能产出桌面组 ID 的已声明资源（合法输出属性以官方 schema 为准）；`EndUserIds` 为待追加的用户 ID 列表（1–10000 项）。本资源不创建桌面组或用户，字段与示例见下文对应章节。
- `ALIYUN::ECD::NetworkPackageAssociation` 只建立「已有互联网访问网络包 ↔ 已有办公网络（工作区）」的关联，不创建办公网络、网络包或云桌面：`Properties.NetworkPackageId` 与 `Properties.OfficeSiteId` 均必填（string），须指向已存在的对象，由 String 参数提供，或引用同模板中能产出对应 ID 的已声明资源的合法输出属性（以官方 schema 为准）。
- 依赖方向：两个 ID 若来自同模板已声明资源，用 `{"Fn::GetAtt": ["<资源逻辑ID>", "<合法输出属性>"]}` 引用即可由 ROS 自动建立创建顺序（隐式依赖，无需额外 `DependsOn`）；若由参数提供已有 ID，则模板层不存在创建依赖，关联能否成立取决于云端对象状态，本页不验证。
- `OfficeSiteId` 同时出现在 `ALIYUN::ECD::Desktops` 与 `ALIYUN::ECD::NetworkPackageAssociation` 的 `Properties` 下，语义同为办公网络（工作区）ID，但分属不同资源；网络包 ID 只能写入 `NetworkPackageAssociation` 的 `NetworkPackageId`，不得跨资源套用字段。字段与示例见下文对应章节。

最小场景：先声明 Bundle（填齐 4 个必填属性），再声明 Desktops（填齐 3 个必填属性并引用 Bundle 输出）。最短局部示例（`<...>` 为占位符，仅示意结构；`Ref` 的目标参数须先在 `Parameters` 中声明）：

```json
{
  "Resources": {
    "<BundleLogicalId>": {
      "Type": "ALIYUN::ECD::Bundle",
      "Properties": {
        "DesktopType": {"Ref": "<DesktopTypeParam>"},
        "ImageId": {"Ref": "<ImageIdParam>"},
        "RootDiskSizeGib": {"Ref": "<RootDiskParam>"},
        "UserDiskSizeGib": {"Ref": "<UserDiskParam>"}
      }
    },
    "<DesktopsLogicalId>": {
      "Type": "ALIYUN::ECD::Desktops",
      "Properties": {
        "BundleId": {"Fn::GetAtt": ["<BundleLogicalId>", "BundleId"]},
        "OfficeSiteId": {"Ref": "<OfficeSiteIdParam>"},
        "PolicyGroupId": {"Ref": "<PolicyGroupIdParam>"}
      }
    }
  },
  "Outputs": {
    "<OutputName>": {
      "Value": {"Fn::GetAtt": ["<DesktopsLogicalId>", "DesktopId"]}
    }
  }
}
```

- 参数类型对应：`DesktopType`、`ImageId`、`BundleId`、`OfficeSiteId`、`PolicyGroupId` 为 string，用 String 参数承载；`RootDiskSizeGib` 为 integer，可用 Number 参数承载，取值必须为整数；`UserDiskSizeGib` 为 list，可用 Json 参数承载列表值并经 `Ref` 传入。参数类型与名称以用户明确指定为准。
- 占位符交付前必须替换为对应类型的实际值，integer/list 字段不得保留字符串占位符；用户指定的逻辑 ID 必须逐字使用，不得以占位符或示例名称替代。

## ALIYUN::ECD::Bundle（桌面捆绑包）

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-bundle

以下属性均位于该资源 `Resources.<逻辑ID>.Properties` 下。

必填属性：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `DesktopType` | string | 桌面规格，须为当前支持的规格；可通过 ECD 桌面套餐（bundles）查询接口获取（摘要中接口名残缺，确切 API 名以官方文档为准），不得编造 |
| `ImageId` | string | 镜像 ID |
| `RootDiskSizeGib` | integer | 系统盘大小，单位 GiB；摘要未给出取值范围，需要时查 GetResourceType |
| `UserDiskSizeGib` | list | 数据盘大小，单位 GiB；当前仅支持设置 1 块数据盘（`Length` 最大 1）；完整路径 `Properties.UserDiskSizeGib`，列表项为数据盘大小；项类型与取值范围摘要未给出，使用前以 GetResourceType 确认 |

可选属性（仅在用户要求或满足启用条件时写入，不主动补齐）：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `BundleName` | string | 捆绑包名称 |
| `Description` | string | 描述 |
| `Language` | string | `AllowedValues`：`zh-CN`、`zh-HK`、`en-US`、`ja-JP` |
| `RootDiskPerformanceLevel` | string | 系统盘性能等级，`AllowedValues`：`PL0`、`PL1`、`PL2`、`PL3` |
| `UserDiskPerformanceLevel` | string | 数据盘性能等级，`AllowedValues`：`PL0`、`PL1`、`PL2`、`PL3` |

可引用输出（`Fn::GetAtt`）：`BundleId`。

## ALIYUN::ECD::Desktops（云桌面）

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops#concept-7739be1

以下属性均位于该资源 `Resources.<逻辑ID>.Properties` 下。

必填属性（均 string）：`BundleId`（桌面捆绑包 ID）、`OfficeSiteId`（工作区 ID）、`PolicyGroupId`（策略组 ID）。

常用可选属性及启用条件（不主动补齐默认值）：

| 属性 | 类型 | 约束与启用条件 |
| --- | --- | --- |
| `Amount` | integer | 创建数量，`Range` 1–300，默认 1 |
| `ChargeType` | string | 计费方式，默认 `PostPaid`（按量付费），`PrePaid` 为包年包月，建议写规范值；`AllowedValues` 还接受别名 `PayAsYouGo`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE` |
| `Period` | integer | 订阅时长，单位由 `PeriodUnit` 决定；仅当 `ChargeType=PrePaid` 时生效且必填；`AllowedValues`：1、2、3、4、5、6、12、24、36、48、60 |
| `PeriodUnit` | string | 时长单位：`Month`、`Year`，默认 `Month`；`AllowedValues` 还接受小写 `month`、`year` |
| `AutoPay` | boolean | 是否开启自动支付；开启时须确保账号满足官方文档所述支付条件（摘要截断，细节以官方文档为准） |
| `AutoRenew` | boolean | 是否自动续费；仅当 `ChargeType=PrePaid` 时生效 |
| `DesktopName` | string | 桌面名称，长度不超过 64 字符；起始字符与其余命名规则摘要不完整，以官方文档为准 |
| `DesktopNameSuffix` | boolean | 批量创建多台桌面时是否自动为名称添加后缀 |
| `EndUserId` | list | 授权使用桌面的用户 ID，可设 1–100 个（`Length` 最大 100）；完整路径 `Properties.EndUserId`，列表项为用户 ID；同一时期一台桌面仅一个用户可使用 |
| `UserAssignMode` | string | 分配模式，`AllowedValues`：`ALL`、`PER_USER`，默认 `ALL`；与 `EndUserId` 配合决定分配方式，行为细节摘要截断，以官方文档为准 |
| `GroupId` | string | 桌面组 ID；桌面组功能处于邀测阶段，需提交工单申请开通 |
| `Hostname` | string | 自定义主机名；仅支持 Windows 云桌面，且对工作区类型有限制（摘要截断，具体限制查询官方文档） |
| `Tags` | list | 键/值对标签，每台桌面最多 20 个（`Length` 最大 20）；完整路径 `Properties.Tags`，列表项子字段名以官方类型定义为准 |
| `VolumeEncryptionEnabled` | boolean | 是否开启磁盘加密 |
| `VolumeEncryptionKey` | string | 开启磁盘加密时使用的 KMS 密钥 ID，可通过 `ListKeys` 接口查询；与 `VolumeEncryptionEnabled` 配合使用 |
| `PromotionId` | string | 促销 ID |

未开放使用（不要写入模板）：`DirectoryId`、`UserName`、`VpcId`。

可引用输出（`Fn::GetAtt`）：`DesktopId`、`OrderId`。

## ALIYUN::ECD::UserDesktopGroupAddition（为桌面组追加授权用户）

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-userdesktopgroupaddition

用途与依赖：为已有桌面组追加一批普通用户（end user）的授权。本资源不创建桌面组、用户或云桌面；`DesktopGroupId` 必须是已存在的桌面组 ID，由参数提供，或引用同模板中能产出桌面组 ID 的已声明资源的合法输出属性（以官方 schema 为准）。桌面组相关功能按上文 `ALIYUN::ECD::Desktops` 的 `GroupId` 字段说明处于邀测阶段，使用前确认已开通；本页不验证开通状态、桌面组或用户 ID 的真实存在性及授权运行时效果。

以下属性均位于该资源 `Resources.<逻辑ID>.Properties` 下。

必填属性：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `DesktopGroupId` | string | 待追加授权的已有桌面组 ID；完整路径 `Properties.DesktopGroupId`，可用 String 参数承载 |
| `EndUserIds` | list | 待授权的普通用户 ID 列表，`Length` 最小 1、最大 10000；完整路径 `Properties.EndUserIds`，列表项为用户 ID，可用 Json 参数承载列表值并经 `Ref` 传入 |

离线摘要未列出其他可选属性；其他部署模式的条件必选项以该资源官方定义为准，需要时查询 GetResourceType，不得臆造字段、枚举、范围或嵌套结构。

可引用输出（`Fn::GetAtt`）：`DesktopGroupId`、`EndUserIds`。

交付前核对：两个必填属性齐全；`EndUserIds` 为列表且长度在 1–10000；`Fn::GetAtt` 属性名仅限上述两个输出；离线校验只核对引用表达式与约束，不验证桌面组或用户 ID 的真实存在性。

### 完整示例（JSON）

适用场景：调用方已持有桌面组 ID 与一批普通用户 ID，仅需把这些用户追加授权到该桌面组。资源逻辑 ID `Primary`、参数名 `PrimaryDesktopGroupId`/`PrimaryEndUserIds`、输出名 `PrimaryResult` 为本例指定命名，须逐字保留，不得改名、加后缀或用其他示例名称替代；复用结构时以用户明确指定的命名逐字替换。两个参数均由调用方提供，不设默认值：`PrimaryDesktopGroupId` 为 String，承载已有桌面组 ID；`PrimaryEndUserIds` 为 Json，承载用户 ID 列表（1–10000 项），`NoEcho: true` 使查询栈时不回显该参数值。输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "EndUserIds"]}` 返回本次追加授权的用户 ID 列表；输出 `Label` 遵循共享 Wiki 的 Outputs 规范。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Description": "为已有桌面组追加授权用户。",
  "Parameters": {
    "PrimaryDesktopGroupId": {
      "Type": "String",
      "Description": "要追加授权的已有桌面组 ID，由调用方提供。"
    },
    "PrimaryEndUserIds": {
      "Type": "Json",
      "Description": "追加授权的用户 ID 列表（1–10000 项），由调用方提供。",
      "NoEcho": true
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::ECD::UserDesktopGroupAddition",
      "Properties": {
        "DesktopGroupId": {
          "Ref": "PrimaryDesktopGroupId"
        },
        "EndUserIds": {
          "Ref": "PrimaryEndUserIds"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Label": "追加授权用户列表",
      "Value": {
        "Fn::GetAtt": [
          "Primary",
          "EndUserIds"
        ]
      }
    }
  }
}
```

### 最小条件控制与输出引用示例

结构片段（非完整模板；`Parameters` 段省略，`<...>` 为占位符，交付前替换为任务实际指定的参数名、逻辑 ID、条件名与取值）：在 `Conditions` 中用 `Fn::Equals` 比较已声明参数与目标取值生成条件；资源与输出各自附加同名 `Condition`，条件不成立时该资源不创建、该输出不生效；输出经 `Fn::GetAtt` 引用同模板已声明资源的合法输出属性。

```json
{
  "Conditions": {
    "<ConditionName>": {"Fn::Equals": [{"Ref": "<DeclaredParam>"}, "<TargetValue>"]}
  },
  "Resources": {
    "<ResourceLogicalId>": {
      "Type": "ALIYUN::ECD::UserDesktopGroupAddition",
      "Condition": "<ConditionName>",
      "Properties": {
        "DesktopGroupId": {"Ref": "<DesktopGroupIdParam>"},
        "EndUserIds": {"Ref": "<EndUserIdsParam>"}
      }
    }
  },
  "Outputs": {
    "<OutputName>": {
      "Condition": "<ConditionName>",
      "Label": "<OutputLabel>",
      "Value": {"Fn::GetAtt": ["<ResourceLogicalId>", "EndUserIds"]}
    }
  }
}
```

- 条件只控制资源/输出是否创建与生效，不放宽属性约束：条件成立时 `EndUserIds` 仍须满足 1–10000 项。
- 输出经 `Fn::GetAtt` 引用的资源若带 `Condition`，输出应附加相同（或逻辑上兼容的）条件，避免条件不成立时引用未创建的资源。
- 条件控制是通用 ROS 能力，具体条件参数、比较值与操作数顺序由当前任务决定，不构成 ECD 产品限制。
- 任务要求为每个候选取值各声明一个条件时，即使某条件未被任何资源或输出引用，也按任务要求逐项声明并核对指定函数与操作数顺序；未被引用的条件在 ROS 中合法，不影响其他资源与输出的创建。

## ALIYUN::ECD::NetworkPackageAssociation（网络包与办公网络关联）

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-networkpackageassociation

用途与前置条件：把已有的互联网访问网络包（Internet access package）关联到已有的办公网络（工作区，workspace/office site）。本资源只建立关联，不创建办公网络、网络包或云桌面；`NetworkPackageId` 与 `OfficeSiteId` 都必须指向已存在的对象，由调用方以 String 参数提供，或引用同模板中能产出对应 ID 的已声明资源的合法输出属性（可引用属性以该资源官方 schema 为准）。关联建立后二者形成绑定关系，可通过输出回读本次关联的办公网络 ID。办公网络与网络包自身的创建类型不在本页来源内，需要新建时先查官方 ROS 资源目录确认类型与必填字段，或由参数提供已有 ID。

以下属性均位于该资源 `Resources.<逻辑ID>.Properties` 下。

必填属性（均 string）：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `NetworkPackageId` | string | 互联网访问网络包 ID；完整路径 `Properties.NetworkPackageId`，用 String 参数承载，或引用已声明资源的合法输出属性 |
| `OfficeSiteId` | string | 办公网络（工作区）ID；完整路径 `Properties.OfficeSiteId`，用 String 参数承载，或引用已声明资源的合法输出属性 |

离线摘要未列出其他可选属性；其他部署模式的条件必选项以该资源官方定义为准，需要时查询 GetResourceType，不得臆造字段、枚举、范围或嵌套结构。网络包是否已被其他办公网络关联、办公网络类型/地域/计费方式的匹配要求、变更与解绑行为等前置条件摘要未给出：影响资源选型或属性有效性时先查询目标官方 schema 或上述官方页面，无法确认则如实说明；不得把某个场景的关联写法推广为产品全局限制。

可引用输出（`Fn::GetAtt`）：`NetworkPackageId`、`OfficeSiteId`。两者与输入属性同名，回显本次关联所用的 ID；`OfficeSiteId` 既是必填输入也是可引用输出，可供下游资源引用或输出核对；本资源不产出带宽、关联状态或桌面 ID 等属性，`Fn::GetAtt` 属性名不得超出上述列表。

### 完整示例（JSON）

适用场景：调用方已持有办公网络 ID 与互联网访问网络包 ID，只需通过模板建立二者关联。资源逻辑 ID `Primary`、参数名 `PrimaryNetworkPackageId`/`PrimaryOfficeSiteId`、输出名 `PrimaryResult` 为本例指定命名，须逐字保留，不得改名、加后缀或用其他示例名称替代；复用结构时以用户明确指定的命名逐字替换。两个参数均为 String 且不设 `Default`，即创建栈时必须由调用方提供：`PrimaryNetworkPackageId` 承载已有网络包 ID，`PrimaryOfficeSiteId` 承载已有办公网络 ID。资源显式写出 `Properties`，仅含上述两个必填属性，不主动补齐可选默认值；输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "OfficeSiteId"]}` 返回本次关联的办公网络 ID，`Label` 遵循共享 Wiki 的 Outputs 规范。本例只使用指定的资源、属性与输出，不引入其他资源，仅做模板生成与离线校验，不验证云端关联结果。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Description": "把已有互联网访问网络包关联到已有办公网络。",
  "Parameters": {
    "PrimaryNetworkPackageId": {
      "Type": "String",
      "Description": "已有的互联网访问网络包 ID，由调用方提供。"
    },
    "PrimaryOfficeSiteId": {
      "Type": "String",
      "Description": "已有的办公网络（工作区）ID，由调用方提供。"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::ECD::NetworkPackageAssociation",
      "Properties": {
        "NetworkPackageId": {
          "Ref": "PrimaryNetworkPackageId"
        },
        "OfficeSiteId": {
          "Ref": "PrimaryOfficeSiteId"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Label": "关联的办公网络 ID",
      "Value": {
        "Fn::GetAtt": [
          "Primary",
          "OfficeSiteId"
        ]
      }
    }
  }
}
```

交付前核对：

- 两个必填属性齐全且均由 string 承载；`Ref` 目标为已声明参数（也可为已声明资源或支持的 ROS 伪参数），`Fn::GetAtt` 目标为已声明资源 `Primary`，属性名在 `NetworkPackageId`、`OfficeSiteId` 之内；用户指定的命名与表达式逐字一致。
- 需要按环境或开关控制是否建立关联时，沿用上文条件控制的通用规则（`Conditions` + `Fn::Equals`，函数与操作数顺序按任务指定，资源与输出附加相同或逻辑兼容的 `Condition`）；条件只控制是否创建/生效，不放宽本资源的必填与类型约束。
- 关联对象是否已存在、网络包是否已被占用、地域与计费是否匹配属云端状态：本页只做模板层离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 引用、命名与填值的通用规则

1. 命名逐字保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位命名仅用于说明结构，禁止固化到用户模板；用户指定的命名及未授权改动的部分必须保留。
2. `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数。
3. `Fn::GetAtt` 只能获取已声明资源的合法输出属性（如 Bundle 的 `BundleId`，Desktops 的 `DesktopId`、`OrderId`，完整列表以官方 schema 为准）；不得把参数或伪参数作为被取属性的资源。两个运算符的合法目标规则相互独立，不得合并为同一组合法目标。
4. 最小补充：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `Amount=1`、`ChargeType=PostPaid`、`PeriodUnit=Month`、`UserAssignMode=ALL`，除非用户要求不必显式写入）；可选能力可以介绍，但须写明启用条件。
5. 显式落实：用户以文字明确指定的规格、模式、版本或默认/自定义配套云服务选择，必须显式写入对应 ROS 属性，即使取值等于服务默认值。
6. 参数元数据：`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户明确指定的字段和值填写，不擅自增改；`Label`、分组等遵循共享 Wiki 规范。
7. 范围边界：本页的资源类型约束只适用于本次涉及的资源，不据此删除模板中既有的非目标资源；修改已有模板时仅改动用户要求的部分，其余内容原样保留。
8. 层级确认：嵌套字段须写明所属资源与完整属性路径，区分 Properties、配置对象与列表项（如 `Properties.UserDiskSizeGib` 属 Bundle，`Properties.EndUserId`、`Properties.Tags` 属 Desktops）；不得凭字段名或 API/SDK 参数推断 ROS 属性层级。任务必需但未确认的字段先查询目标官方 schema，无法确认则如实说明。
9. 参数必填性：ROS 参数未设 `Default` 即为创建栈时必须由调用方提供的必填参数；表达必填性用不设 `Default`，不得添加用户未指定或未经官方 schema 核实的参数元数据字段（如 `Required`）来表达必填性。`AllowedValues` 等约束元数据的取值与顺序按用户明确指定逐字填写，未指定时不擅自增改。

## 必要校验（交付前）

1. 回读写入的模板文件，确认 JSON 可解析（离线最低要求）。
2. 必填属性齐全：Bundle 的 `DesktopType`、`ImageId`、`RootDiskSizeGib`、`UserDiskSizeGib`；Desktops 的 `BundleId`、`OfficeSiteId`、`PolicyGroupId`。
   - 若含 `ALIYUN::ECD::UserDesktopGroupAddition`：`DesktopGroupId`、`EndUserIds` 必填。
   - 若含 `ALIYUN::ECD::NetworkPackageAssociation`：`NetworkPackageId`、`OfficeSiteId` 必填，均为 string，由 String 参数或已声明资源的合法输出承载。
3. 枚举、范围与长度符合约束：`Amount` 1–300、`Period` 枚举、`ChargeType`/`PeriodUnit`/`Language`/磁盘性能等级枚举、`UserDiskSizeGib` 长度上限 1、`EndUserId` 长度上限 100、`Tags` 长度上限 20。
   - `UserDesktopGroupAddition` 的 `EndUserIds` 列表长度须在 1–10000 之间。
4. 条件必填与生效条件：`ChargeType=PrePaid` 时 `Period` 必填；`AutoRenew` 仅对 `PrePaid` 生效；`VolumeEncryptionKey` 配合磁盘加密启用。
5. 引用核对：`Ref` 目标为已声明资源/参数/伪参数；`Fn::GetAtt` 目标为已声明资源且属性属于该类型的可引用输出列表；用户指定的命名与引用表达式逐字一致。
   - `NetworkPackageAssociation` 的 `Fn::GetAtt` 属性名仅限 `NetworkPackageId`、`OfficeSiteId`；输出名称与表达式按用户指定逐字核对。
6. `aliyun_api` 可用时调用 `ValidateTemplate`（product="ros"，`TemplateURL` 可传工作目录内本地文件路径）；失败则分析错误、修复后重试（最多 5 轮，与共享校验流程一致）。
7. 离线或工具缺失时注明仅完成离线校验；以上均不构成对库存、权限、部署或运行时健康的验证。

## 易错点

- `UserDiskSizeGib` 是列表且最多 1 项（`Length` 最大 1），不是单个整数；勿与 `RootDiskSizeGib`（integer）混淆。
- Desktops 必填 `OfficeSiteId` 与 `PolicyGroupId`；`DirectoryId`、`UserName`、`VpcId` 未开放使用，勿与 `OfficeSiteId` 混用。
- `Period`、`AutoRenew` 仅在 `ChargeType=PrePaid` 时生效，且 `Period` 在 PrePaid 下必填。
- Bundle 的输出仅 `BundleId`；Desktops 的输出为 `DesktopId`、`OrderId`；`Fn::GetAtt` 属性名须与官方输出一致。
- `UserDesktopGroupAddition` 的 `EndUserIds`（list，1–10000 项）与 `Desktops` 的 `EndUserId`（list，最多 100 项）是不同资源的不同属性，名称与长度上限均不同，勿混用。
- `UserDesktopGroupAddition` 只追加授权，不创建桌面组，`DesktopGroupId` 须指向已有桌面组；其输出为 `DesktopGroupId`、`EndUserIds`，勿与 Desktops 的 `DesktopId`、`OrderId` 混用。
- `NetworkPackageAssociation` 只建立关联，不创建办公网络或网络包；`NetworkPackageId` 与 `OfficeSiteId` 均必填，缺一即无法建立关联；其输出为 `NetworkPackageId`、`OfficeSiteId`，勿与 Desktops 的 `DesktopId`、`OrderId` 或 Bundle 的 `BundleId` 混用。
- `OfficeSiteId` 在 Desktops 与 NetworkPackageAssociation 中同名同义，但分属不同资源的 `Properties`；网络包 ID 只能写入 `NetworkPackageAssociation` 的 `NetworkPackageId`，不得凭字段名把 API/SDK 参数搬进 ROS 层级。
- 关联的云端前置条件（对象是否存在、网络包是否已被其他办公网络占用、地域与计费匹配）离线摘要未给出：先查官方 schema/文档再下结论，不得臆造约束，也不得把示例中的关联写法当成产品全局限制。
