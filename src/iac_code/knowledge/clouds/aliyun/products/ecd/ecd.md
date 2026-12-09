# 无影云桌面 ECD ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/ecd/ecd.md`

## 适用范围与来源

- 适用于生成、完善与离线校验阿里云无影云桌面 ECD 的原生 ROS 模板，覆盖 `ALIYUN::ECD::Bundle`（桌面捆绑包/套餐）与 `ALIYUN::ECD::Desktops`（云桌面）的资源关系、输入约束与可引用输出。
- 本页同时覆盖 `ALIYUN::ECD::UserDesktopGroupAddition`（为已有桌面组追加授权普通用户）的资源关系、输入约束与可引用输出，并附完整 ROS JSON 示例，见下文对应资源章节。
- 字段约束依据官方 ROS 资源类型文档及 GetResourceType 属性离线摘要，来源：
  - ALIYUN::ECD::Bundle：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-bundle
  - ALIYUN::ECD::Desktops：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops#concept-7739be1
  - ALIYUN::ECD::UserDesktopGroupAddition：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-userdesktopgroupaddition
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

用途与依赖：为已有桌面组追加一批普通用户（end user）的授权。本资源不创建桌面组、用户或云桌面；使用已有云电脑池时，通过 String 参数传入其 `DesktopGroupId`。同栈中创建云电脑池时，可通过 `Fn::GetAtt` 引用 `ALIYUN::ECD::DesktopGroup` 的 `DesktopGroupId`。 [云电脑池资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktopgroup)

以下属性均位于该资源 `Resources.<逻辑ID>.Properties` 下。

必填属性：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `DesktopGroupId` | string | 待追加授权的已有桌面组 ID；完整路径 `Properties.DesktopGroupId`，可用 String 参数承载 |
| `EndUserIds` | list | 待授权的普通用户 ID 列表，`Length` 最小 1、最大 10000；完整路径 `Properties.EndUserIds`，每项为字符串形式的用户 ID，可经 `Ref` 引用 Json 参数传入数组 |

离线摘要未列出其他可选属性；其他部署模式的条件必选项以该资源官方定义为准，需要时查询 GetResourceType，不得臆造字段、枚举、范围或嵌套结构。

可引用输出（`Fn::GetAtt`）：`DesktopGroupId`、`EndUserIds`。

交付前核对：两个必填属性齐全；`EndUserIds` 为列表且长度在 1–10000；`Fn::GetAtt` 属性名仅限上述两个输出；离线校验只核对引用表达式与约束，不验证桌面组或用户 ID 的真实存在性。

### 完整示例（JSON）

适用场景：调用方已持有桌面组 ID 与一批普通用户 ID，仅需把这些用户追加授权到该桌面组。资源逻辑 ID `Primary`、参数名 `PrimaryDesktopGroupId`/`PrimaryEndUserIds`、输出名 `PrimaryResult` 为本例指定命名，须逐字保留，不得改名、加后缀或用其他示例名称替代；复用结构时以用户明确指定的命名逐字替换。两个参数均由调用方提供，不设默认值：`PrimaryDesktopGroupId` 为 String，承载已有桌面组 ID；`PrimaryEndUserIds` 为 Json，承载用户 ID 列表（1–10000 项），参数的 `NoEcho: true` 遮盖资源栈创建和查看时的输入。输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "EndUserIds"]}` 读取本次授权的用户 ID 列表，并在输出项上另设 `NoEcho: true`，遮盖资源栈输出。 [ROS 输出语法](https://help.aliyun.com/zh/ros/user-guide/outputs)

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
      "NoEcho": true,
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
      "NoEcho": true,
      "Value": {"Fn::GetAtt": ["<ResourceLogicalId>", "EndUserIds"]}
    }
  }
}
```

- 条件只控制资源/输出是否创建与生效，不放宽属性约束：条件成立时 `EndUserIds` 仍须满足 1–10000 项。
- 输出经 `Fn::GetAtt` 引用的资源若带 `Condition`，输出应附加相同（或逻辑上兼容的）条件，避免条件不成立时引用未创建的资源。
- 条件控制是通用 ROS 能力，具体条件参数、比较值与操作数顺序由当前任务决定，不构成 ECD 产品限制。
- 任务要求为每个候选取值各声明一个条件时，即使某条件未被任何资源或输出引用，也按任务要求逐项声明并核对指定函数与操作数顺序；未被引用的条件在 ROS 中合法，不影响其他资源与输出的创建。

## 引用、命名与填值的通用规则

1. 命名逐字保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位命名仅用于说明结构，禁止固化到用户模板；用户指定的命名及未授权改动的部分必须保留。
2. `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数。
3. `Fn::GetAtt` 只能获取已声明资源的合法输出属性（如 Bundle 的 `BundleId`，Desktops 的 `DesktopId`、`OrderId`，完整列表以官方 schema 为准）；不得把参数或伪参数作为被取属性的资源。两个运算符的合法目标规则相互独立，不得合并为同一组合法目标。
4. 最小补充：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `Amount=1`、`ChargeType=PostPaid`、`PeriodUnit=Month`、`UserAssignMode=ALL`，除非用户要求不必显式写入）；可选能力可以介绍，但须写明启用条件。
5. 显式落实：用户以文字明确指定的规格、模式、版本或默认/自定义配套云服务选择，必须显式写入对应 ROS 属性，即使取值等于服务默认值。
6. 参数元数据：`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户明确指定的字段和值填写，不擅自增改；`Label`、分组等遵循共享 Wiki 规范。
7. 范围边界：本页的资源类型约束只适用于本次涉及的资源，不据此删除模板中既有的非目标资源；修改已有模板时仅改动用户要求的部分，其余内容原样保留。
8. 层级确认：嵌套字段须写明所属资源与完整属性路径，区分 Properties、配置对象与列表项（如 `Properties.UserDiskSizeGib` 属 Bundle，`Properties.EndUserId`、`Properties.Tags` 属 Desktops）；不得凭字段名或 API/SDK 参数推断 ROS 属性层级。任务必需但未确认的字段先查询目标官方 schema，无法确认则如实说明。
9. 参数必填性：本页示例中的参数未设 `Default`，调用方需提供取值。ROS 参数语法也支持用 `Required` 显式设置必填性。`AllowedValues` 等约束元数据的取值与顺序按用户明确指定逐字填写。 [ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)

## 必要校验（交付前）

1. 回读写入的模板文件，确认 JSON 可解析（离线最低要求）。
2. 必填属性齐全：Bundle 的 `DesktopType`、`ImageId`、`RootDiskSizeGib`、`UserDiskSizeGib`；Desktops 的 `BundleId`、`OfficeSiteId`、`PolicyGroupId`。
   - 若含 `ALIYUN::ECD::UserDesktopGroupAddition`：`DesktopGroupId`、`EndUserIds` 必填。
3. 枚举、范围与长度符合约束：`Amount` 1–300、`Period` 枚举、`ChargeType`/`PeriodUnit`/`Language`/磁盘性能等级枚举、`UserDiskSizeGib` 长度上限 1、`EndUserId` 长度上限 100、`Tags` 长度上限 20。
   - `UserDesktopGroupAddition` 的 `EndUserIds` 列表长度须在 1–10000 之间。
4. 条件必填与生效条件：`ChargeType=PrePaid` 时 `Period` 必填；`AutoRenew` 仅对 `PrePaid` 生效；`VolumeEncryptionKey` 配合磁盘加密启用。
5. 引用核对：`Ref` 目标为已声明资源/参数/伪参数；`Fn::GetAtt` 目标为已声明资源且属性属于该类型的可引用输出列表；用户指定的命名与引用表达式逐字一致。
6. `aliyun_api` 可用时调用 `ValidateTemplate`（product="ros"，`TemplateURL` 可传工作目录内本地文件路径）；失败则分析错误、修复后重试（最多 5 轮，与共享校验流程一致）。
7. 离线或工具缺失时注明仅完成离线校验；以上均不构成对库存、权限、部署或运行时健康的验证。

## 易错点

- `UserDiskSizeGib` 是列表且最多 1 项（`Length` 最大 1），不是单个整数；勿与 `RootDiskSizeGib`（integer）混淆。
- Desktops 必填 `OfficeSiteId` 与 `PolicyGroupId`；`DirectoryId`、`UserName`、`VpcId` 未开放使用，勿与 `OfficeSiteId` 混用。
- `Period`、`AutoRenew` 仅在 `ChargeType=PrePaid` 时生效，且 `Period` 在 PrePaid 下必填。
- Bundle 的输出仅 `BundleId`；Desktops 的输出为 `DesktopId`、`OrderId`；`Fn::GetAtt` 属性名须与官方输出一致。
- `UserDesktopGroupAddition` 的 `EndUserIds`（list，1–10000 项）与 `Desktops` 的 `EndUserId`（list，最多 100 项）是不同资源的不同属性，名称与长度上限均不同，勿混用。
- `UserDesktopGroupAddition` 只追加授权，不创建桌面组，`DesktopGroupId` 须指向已有桌面组；其输出为 `DesktopGroupId`、`EndUserIds`，勿与 Desktops 的 `DesktopId`、`OrderId` 混用。
