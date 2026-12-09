# 云存储网关（Cloud Storage Gateway）ROS 资源参考

本页 Wiki 读取路径：`knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md`。覆盖阿里云 ROS 资源 `ALIYUN::CloudStorageGateway::Gateway` 与数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`，用于生成或复核原生 ROS 模板。字段依据随附离线官方摘要（ROS 资源目录 / GetResourceType 属性摘要）与「官方来源」章节所列链接；摘要截断处已逐处标注，启用前须查询目标官方 schema，不得猜测取值。本页仅支撑模板编写与离线校验，不宣称云端库存、权限、部署或运行时健康已验证；数据源查询的 StorageBundle 是否真实存在只能在部署时确认。

本页同时覆盖列表查询数据源 `DATASOURCE::CloudStorageGateway::StorageBundles`（字段依据同一离线官方摘要，来源见「官方来源」）。单数 `StorageBundle` 与复数 `StorageBundles` 是不同资源类型，输入与输出属性均不同，选型与引用时不得混用。

本页同时覆盖网关集群**创建**资源 `ALIYUN::CloudStorageGateway::StorageBundle`（新建集群），字段约束与完整模板示例见「ALIYUN::CloudStorageGateway::StorageBundle 属性约束与输出」章节，官方来源已列入「官方来源」。它与只读数据源 `DATASOURCE::CloudStorageGateway::StorageBundle` 是不同资源类型：前者创建集群、必填输入 `StorageBundleName`，后者查询已有集群、必填输入 `StorageBundleId`。新建集群用该创建资源；查询**已有**集群仍用单数/复数数据源。三者是不同资源类型，输入与输出清单须分别按各自类型核对，不得混用。

本页同时覆盖网关日志资源 `ALIYUN::CloudStorageGateway::GatewayLogging`（创建类资源，为既有网关启用日志，日志目标由日志服务 SLS 的 project/logstore 名称指定），字段约束、环境前置条件、输出说明与完整模板示例见「ALIYUN::CloudStorageGateway::GatewayLogging 属性约束与输出」章节，官方来源已列入「官方来源」。该资源不创建网关：目标网关是环境前置条件，其 ID 由调用方提供，或引用本模板已声明的 `ALIYUN::CloudStorageGateway::Gateway` 资源的 `GatewayId` 输出。它与创建网关的 `ALIYUN::CloudStorageGateway::Gateway` 是不同资源类型：前者为既有网关启用日志、必填输入 `GatewayId`/`SlsLogstore`/`SlsProject`，后者创建网关、必填输入 `Category`/`Location`/`Name`/`Type`。上文逐段递进的覆盖说明应合并理解：本页现覆盖 Gateway、GatewayLogging、StorageBundle 三个创建类资源，以及 `DATASOURCE::CloudStorageGateway::StorageBundle`、`DATASOURCE::CloudStorageGateway::StorageBundles` 两个只读数据源；五者是不同资源类型，输入与输出清单须分别按各自类型核对，不得混用。

## 导航

- 资源与数据源速查、资源关系与典型场景（先查已有 StorageBundle，再声明 Gateway）
- Gateway 必填、可选与条件必填属性
- GatewayLogging 日志资源（ALIYUN::CloudStorageGateway::GatewayLogging）必填属性、环境前置条件、输出说明与为既有网关启用日志的完整模板示例
- StorageBundle 创建资源（ALIYUN::CloudStorageGateway::StorageBundle）属性约束、输出与新建集群完整模板示例
- StorageBundle 数据源输入与输出
- 模板示例（占位符最短局部）
- 引用与命名通用规则
- 易错点与必要校验
- 查询顺序与重试、官方来源
- StorageBundles 列表数据源输入与输出、完整模板示例与最小条件控制模式

## 官方来源

- Gateway 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway
- GatewayLogging 资源文档（为网关启用日志）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gatewaylogging
- StorageBundle 创建资源文档（新建网关集群）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle
- StorageBundle 数据源文档：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle
- StorageBundles 列表数据源文档：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles
- 字段类型、必填性、枚举与范围来自随附离线官方摘要；URL 仅记录出处，不需要网络访问。摘要中被截断的描述见「查询顺序与重试」，启用前须查官方 schema 确认。

## 资源与数据源速查

| 类型 | 用途 | 必填属性（Properties 下） | 可用输出属性（Fn::GetAtt） |
| --- | --- | --- | --- |
| `ALIYUN::CloudStorageGateway::Gateway` | 创建网关 | `Category`、`Location`、`Name`、`Type` | `GatewayId` |
| `ALIYUN::CloudStorageGateway::GatewayLogging` | 为既有网关启用日志（创建类资源，不创建网关，目标网关须已存在或由本模板先行创建） | `GatewayId`、`SlsLogstore`、`SlsProject` | 离线摘要未列出可用输出属性（属未确认，不是「没有输出」）；资源本身可经 `Ref` 引用，`Fn::GetAtt` 属性清单启用前须查官方 schema |
| `DATASOURCE::CloudStorageGateway::StorageBundle` | 查询已有网关集群（只读，不创建资源，目标集群须已存在） | `StorageBundleId` | `CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName` |
| `DATASOURCE::CloudStorageGateway::StorageBundles` | 查询已有网关集群列表（只读，不创建资源，目标集群须已存在） | 离线摘要未列必填属性；已确认输入仅可选 `RefreshOptions` | `StorageBundleIds`、`StorageBundles` |
| `ALIYUN::CloudStorageGateway::StorageBundle` | 新建网关集群（创建类资源，会创建云资源） | `StorageBundleName` | `CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName` |

## 资源关系与典型场景

- 数据源用于查询**已有**网关集群：输入 `Properties.StorageBundleId`（必填）由调用方提供已知集群 ID，查询结果经输出属性暴露；本页不覆盖集群创建类资源，需要时查询官方资源目录。
- 范围补充：上一条「本页不覆盖集群创建类资源」仅指数据源类型自身只读、不创建集群；本页已覆盖创建类资源 `ALIYUN::CloudStorageGateway::StorageBundle`（见下文「ALIYUN::CloudStorageGateway::StorageBundle 属性约束与输出」）。选型时「查询已有集群」用数据源、「新建集群」用创建资源；离线摘要未覆盖的字段仍须查询官方资源目录/schema。
- 列表查询用 `DATASOURCE::CloudStorageGateway::StorageBundles`：不必提供集群 ID，经 `Fn::GetAtt` 输出 `StorageBundleIds`、`StorageBundles`，适合盘点已有集群或把结果交给后续编排；已知单个集群 ID 并需要其详情时用单数 `StorageBundle`。两类数据源的属性名不可互换（见下文各自章节）。
- Gateway 的 `Properties.StorageBundleId` 虽标记可选，但为**条件必填**：未指定 `Properties.ResourceRegionId` 时必须指定 `Properties.StorageBundleId`。
- `Gateway.Properties.StorageBundleId` 取单个集群 ID（string），不能整体接收列表数据源的 `StorageBundleIds` 输出；需要单个 ID 时改用单数数据源查询、由调用方参数直接提供，或按 ROS 官方文档确认的列表元素选择方式处理（元素结构未确认时先查官方 schema）。
- 典型编排：同一模板 `Resources` 中先声明数据源查询已有 StorageBundle，再声明 Gateway，让 Gateway 的 `Properties.StorageBundleId` 通过 `Fn::GetAtt` 引用数据源的 `StorageBundleId` 输出，形成隐式依赖（先查询、后创建）；集群 ID 也可由调用方参数经 `Ref` 直接提供。引用表达式：`{"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}`。
- 新建集群编排：无可复用集群时，先声明 `ALIYUN::CloudStorageGateway::StorageBundle` 资源新建集群，再让 Gateway 的 `Properties.StorageBundleId` 通过 `{"Fn::GetAtt": ["<集群资源逻辑ID>", "StorageBundleId"]}` 引用该资源输出，形成隐式依赖（先建集群、后建网关）。该资源输出与单数数据源输出同名 `StorageBundleId`，`Fn::GetAtt` 的第一个元素须为本模板中实际声明的逻辑 ID，按「新建」或「查已有」场景选型，不得混用。
- 启用网关日志：以既有网关为环境前置条件，声明 `ALIYUN::CloudStorageGateway::GatewayLogging`，其 `Properties.GatewayId` 由调用方参数经 `Ref` 提供已知网关 ID；同一模板中已声明 Gateway 资源时，也可通过 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}` 引用该资源输出，形成隐式依赖（先建网关、后启用日志）。`Properties.SlsProject`、`Properties.SlsLogstore` 由调用方提供日志服务 project/logstore 名称。网关与 SLS 项目/日志库是否真实存在、服务开通与授权属部署期条件，只能在部署时确认，本页离线校验不覆盖、不宣称已验证。
- 选型区分：创建网关用 `ALIYUN::CloudStorageGateway::Gateway`，为既有网关启用日志用 `ALIYUN::CloudStorageGateway::GatewayLogging`，新建网关集群用 `ALIYUN::CloudStorageGateway::StorageBundle`，查询已有集群用单数/复数数据源。各类型的必填输入与输出清单分别按各自类型核对，不得跨类型套用属性名；`GatewayLogging.Properties.GatewayId` 是输入，`Gateway` 的 `GatewayId` 是输出，二者经 `Fn::GetAtt` 对接而非同名互换。
- 数据源输出属性经 `Fn::GetAtt` 获取，不属于 `Properties`，可用于 `Outputs` 或其他资源属性，合法属性清单见上表。
- 条件化启用/跳过：需要按参数取值启用或跳过资源/输出时，在 `Conditions` 中用 `Fn::Equals` 定义条件（第一操作数 `{"Ref": "<参数名>"}`，第二操作数为对应字面值），并在资源或输出上写 `"Condition": "<条件名>"`。输出引用被条件化的资源时，应为输出设置相同条件，避免条件不成立时引用未创建的资源。用户要求为每个取值定义条件时，须逐一声明全部条件，包括未挂到任何资源或输出的条件，不得只声明被引用的条件。

## ALIYUN::CloudStorageGateway::Gateway 属性约束

以下字段均为该资源 `Properties` 下的顶层属性，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。

必填属性（均为 string，模板中需显式提供）：

- `Properties.Category`：网关类别。官方描述给出默认值 `Cloud`；摘要未枚举 AllowedValues，其他取值需查官方 schema。必填属性按用户输入显式写入或引用参数，不擅自代填默认值。
- `Properties.Location`：网关位置。AllowedValues：`Cloud`、`On_Premise`（逐字一致，注意下划线）。
- `Properties.Name`：网关名称。须以字母或中文字符开头；摘要含 60 字符的长度约束且文本截断（最小长度与允许字符集未完整给出），完整命名规则以官方文档为准。
- `Properties.Type`：网关类型。AllowedValues：`File`、`Iscsi`（大小写逐字一致）。

可选属性（仅介绍能力与启用条件，生成模板时不主动补写）：

- `Properties.Description`（string）：网关描述，Length Min 0、Max 255。
- `Properties.GatewayClass`（string）：网关规格。本地（数据中心）网关可忽略；云上部署的要求与取值在摘要中截断，规格枚举必须查官方 schema，不得猜测。
- `Properties.PostPaid`（boolean）：`true` 按量付费，`false` 包年包月（订阅）；官方默认 `false`。
- `Properties.PublicNetworkBandwidth`（integer）：公网带宽，Range Min 5、Max 200；仅云网关支持，本地网关可忽略；其余配置前提在摘要中截断。
- `Properties.ReleaseAfterExpiration`（boolean）：包年包月到期后是否释放网关；`true` 自动释放，`false` 的完整语义在摘要中截断，以官方文档为准。
- `Properties.ResourceRegionId`（string）：资源所在地域 ID；与 `StorageBundleId` 存在上述条件必填关系。
- `Properties.StorageBundleId`（string）：网关集群 ID。条件必填：未指定 `ResourceRegionId` 时必须指定；可引用数据源输出。
- `Properties.VSwitchId`（string）：交换机 ID。本地网关可忽略；摘要含「vSwitch 必须位于同一…」的截断约束，启用前查官方 schema 确认完整网络/地域要求。
- `Properties.SecondaryVSwitchId`（string）：备用交换机 ID。
- `Properties.UntrustedEnvId`（string）：非可信环境 ID。
- `Properties.UntrustedEnvInstanceType`（string）：非可信环境实例规格；摘要未提供枚举，需要时查官方 schema。

输出：`Fn::GetAtt` 可取 `GatewayId`。

## ALIYUN::CloudStorageGateway::GatewayLogging 属性约束与输出

`ALIYUN::CloudStorageGateway::GatewayLogging` 用于为网关启用日志（GatewayLogging），属创建类资源；日志目标由 `SlsProject` 与 `SlsLogstore` 指定，即日志服务（SLS）的 project 名称与 logstore（日志库）名称。本资源不创建网关，而是以既有网关为环境前置条件，`GatewayId` 指向要启用日志的网关；它与 `ALIYUN::CloudStorageGateway::Gateway`（创建网关）、`ALIYUN::CloudStorageGateway::StorageBundle`（新建集群）是不同资源类型，类型名与输入/输出清单不得混用（易错差异见「易错点与必要校验」）。官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gatewaylogging 。

以下字段均为该资源 `Properties` 下的顶层属性，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级：

- `Properties.GatewayId`（string，必填）：网关 ID，指向要启用日志的既有网关，由调用方提供已知网关 ID；同一模板中已声明 `ALIYUN::CloudStorageGateway::Gateway` 时，也可通过 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}` 引用其输出（新建网关的集群/网络条件见上文 Gateway 与 StorageBundle 章节）。取单个网关 ID（string），不能整体接收列表类输出。
- `Properties.SlsProject`（string，必填）：日志服务 SLS 的 project 名称（名称而非 ID），由调用方提供。
- `Properties.SlsLogstore`（string，必填）：日志服务 SLS 的 logstore 名称（名称而非 ID），由调用方提供；与 `SlsProject` 是两个独立属性，分别指定项目与项目内的日志库，不得合并、互换或省略其一。

必填性与属性补充范围：离线官方摘要确认的必填输入即上述三项（均为 string），且未列出可选属性；其他部署模式的条件必选项与摘要未覆盖的属性，须依据该资源官方定义（`GetResourceType`）核对，不得从 Gateway、StorageBundle 或 SLS 侧 API/SDK 参数推断额外必填项或嵌套结构。生成模板时仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（通用规则见「引用与命名通用规则」）。

环境前置条件与适用范围：本场景以既有网关为前置条件，`GatewayId` 须指向真实存在的网关，`SlsProject`/`SlsLogstore` 须指向调用方在日志服务侧使用的 project/logstore。本页不覆盖 SLS 侧项目/日志库的创建资源，需要新建时查询日志服务官方资源目录。目标网关与 SLS project/logstore 是否真实存在、名称是否合规、地域与账号权限是否满足、日志是否实际投递，均属部署期条件，只能在部署时确认；本页离线校验不覆盖，也不宣称已验证。摘要未给出这三个属性的长度、字符集或枚举约束，需要时先查官方 schema，不得臆造取值。

输出：公开需求指定的输出表达为 `{"Ref": "Primary"}`，即 `Ref` 引用本模板中已声明的该资源逻辑 ID；`Ref` 引用已声明资源属 ROS 通用能力，与 `Fn::GetAtt` 的合法目标分别见「引用与命名通用规则」。离线官方摘要的「可用输出属性」一栏未列出 `ALIYUN::CloudStorageGateway::GatewayLogging` 的任何 `Fn::GetAtt` 属性，应视为**未确认**而非「没有输出」：需要经 `Fn::GetAtt` 读取具体属性时，先按「查询顺序与重试」查该类型官方 schema/文档确认属性名与类型，确认前不得写入未经核实的属性名，也不得把 Gateway 的 `GatewayId` 或 StorageBundle 的输出清单套用到本资源。`Ref` 的实际返回值以部署结果为准，离线不作断言。

### GatewayLogging 为既有网关启用日志完整模板示例

下例为完整原生 ROS JSON 模板，适用于「为既有网关启用日志并输出该日志资源引用」的最小场景：仅声明一个创建资源 `Primary`（`ALIYUN::CloudStorageGateway::GatewayLogging`），其 `Properties.GatewayId`、`Properties.SlsLogstore`、`Properties.SlsProject` 分别通过 `Ref` 引用 String 参数 `PrimaryGatewayId`、`PrimarySlsLogstore`、`PrimarySlsProject`；输出 `PrimaryResult` 的 `Value` 为 `{"Ref": "Primary"}`。既有网关为环境前置条件，本例不创建 Gateway，也不创建 SLS 资源。本例的逻辑 ID `Primary`、参数名 `PrimaryGatewayId`/`PrimarySlsLogstore`/`PrimarySlsProject`、输出名 `PrimaryResult` 及上述引用表达式为该公开需求逐字指定，须原样保留，不得改名、加后缀或用其他名称替代（通用规则见「引用与命名通用规则」）；它们也不构成其他场景的默认命名。

输入说明：三个参数均由调用方提供，`Type` 为 `String` 且不写 `Default`（ROS 以「无默认值」表达必填，调用方必须传值）；`PrimaryGatewayId` 传既有网关 ID，`PrimarySlsProject`、`PrimarySlsLogstore` 传日志服务 project/logstore 名称，本例不代填任何具体取值，实际取值须满足官方 schema 与目标 SLS 命名规则（约束未确认处先查官方文档）。本例未写参数级 `AllowedValues`、`AssociationProperty` 等元数据：官方未给出这三个属性的枚举，产品级关联值不得臆造（决断规则见「易错点与必要校验」）；参数全部由调用方提供时不主动施加额外取值约束。按需求仅使用指定的资源、属性与输出：不添加 Gateway、StorageBundle 或数据源资源，不添加 `Conditions`、`Metadata` 或其他输出，每个资源的 `Properties` 均显式写出；若用户要求按参数取值启用/跳过资源，套用「最小条件控制与输出引用模式（占位符）」的通用规则另行条件化，不在本例中主动添加。示例仅证明 JSON 语法与引用结构（离线），网关与 SLS 目标是否存在、权限与部署结果只能在部署时确认。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryGatewayId": {
      "Type": "String"
    },
    "PrimarySlsLogstore": {
      "Type": "String"
    },
    "PrimarySlsProject": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CloudStorageGateway::GatewayLogging",
      "Properties": {
        "GatewayId": {"Ref": "PrimaryGatewayId"},
        "SlsLogstore": {"Ref": "PrimarySlsLogstore"},
        "SlsProject": {"Ref": "PrimarySlsProject"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Ref": "Primary"}
    }
  }
}
```

创建后校验：离线阶段逐项核对 JSON 可解析、`ROSTemplateFormatVersion` 为 `"2015-09-01"`、三个必填属性已显式提供且各自 `Ref` 指向已声明的 String 参数、`Resources` 仅含 `Primary` 且类型逐字为 `ALIYUN::CloudStorageGateway::GatewayLogging`、输出 `PrimaryResult` 的 `Value` 逐字为 `{"Ref": "Primary"}`。部署成功后经输出 `PrimaryResult` 读取该资源引用；日志是否实际写入目标 logstore 属部署期/运行时验证，实际取值以部署结果为准，离线校验不等同、不宣称已完成。

## ALIYUN::CloudStorageGateway::StorageBundle 属性约束与输出

`ALIYUN::CloudStorageGateway::StorageBundle` 用于**新建**网关集群（StorageBundle），即 Gateway 所依赖的集群对象，属创建类资源；它与查询已有集群的数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`、`DATASOURCE::CloudStorageGateway::StorageBundles` 是不同资源类型，前缀、必填输入与适用场景不同，类型名与输入/输出清单不得混用（易错差异见「易错点与必要校验」）。官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle 。

以下字段均为该资源 `Properties` 下的顶层属性，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级：

- `Properties.StorageBundleName`（string，必填）：网关集群名称，长度 1–60 个字符。离线官方摘要已确认可包含字母、数字、句点（.）、下划线（_）；该描述在摘要中被截断，完整允许字符集与起始字符要求未确认，启用前须查官方 schema/文档确认完整命名规则，不得猜测取值。
- `Properties.Description`（string，可选）：网关集群描述，Length Min 0、Max 128（注意与 Gateway 的 `Description` 上限 255 不同）。生成模板时不主动补写该可选属性。

创建所需条件与适用范围：离线官方摘要确认的必填输入仅 `StorageBundleName`，摘要列出的属性不含网络参数（如 `VSwitchId`）或计费参数，最小创建仅需调用方提供合规的集群名称；其他部署模式的条件必选项摘要未覆盖，须依据该资源官方定义（`GetResourceType`）核对，不得从 Gateway 或数据源字段推断额外必填项。服务开通、地域可用性、配额与目标账号的资源创建权限属部署期条件，只能在部署时确认，本页离线校验不覆盖，也不宣称已验证。

输出属性（`Fn::GetAtt`）：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`。输出类型离线摘要未提供，不得猜测，需要时查官方 schema。`StorageBundleId` 为新建集群的 ID，可供 `Gateway.Properties.StorageBundleId` 引用或经 `Outputs` 暴露；`StorageBundleName`、`Description` 既是输入也是输出属性——输入写在 `Properties`，输出经 `Fn::GetAtt` 读取，层级不同，输出同名不代表可省略输入。该资源没有 `StorageBundleId` **输入**属性，不得把单数数据源的必填输入套用到本资源。

### StorageBundle 新建集群完整模板示例

下例为完整原生 ROS JSON 模板，适用于「通过 ROS 新建一个网关集群并输出其集群 ID」的最小场景：仅声明一个创建资源 `Primary`（`ALIYUN::CloudStorageGateway::StorageBundle`），其 `Properties.StorageBundleName` 通过 `Ref` 引用 String 参数 `PrimaryStorageBundleName`；输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "StorageBundleId"]}` 返回新建集群 ID，不创建 Gateway，也不使用数据源。本例的逻辑 ID `Primary`、参数名 `PrimaryStorageBundleName`、输出名 `PrimaryResult` 及上述引用表达式为该公开需求逐字指定，须原样保留，不得改名、加后缀或用其他名称替代（通用规则见「引用与命名通用规则」）；它们也不构成其他场景的默认命名。

输入说明：`PrimaryStorageBundleName` 由调用方提供，不写 `Default`（ROS 以「无默认值」表达必填，调用方必须传值），取值须满足 1–60 个字符及上节所述官方字符集约束（截断部分先查官方 schema）。本例未写参数级 `AllowedValues`、`AssociationProperty` 等元数据：名称为自由文本，官方未给出枚举，产品级关联值不得臆造（决断规则见「易错点与必要校验」）；参数全部由调用方提供时不主动施加额外取值约束。按需求仅使用指定的资源、属性与输出：不代填可选的 `Description`，不添加 `Conditions` 或其他资源。示例仅证明 JSON 语法与引用结构（离线），名称合规性、创建权限与部署结果只能在部署时确认。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryStorageBundleName": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CloudStorageGateway::StorageBundle",
      "Properties": {
        "StorageBundleName": {"Ref": "PrimaryStorageBundleName"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "StorageBundleId"]}
    }
  }
}
```

创建后校验：离线阶段逐项核对 JSON 可解析、`ROSTemplateFormatVersion` 为 `"2015-09-01"`、必填 `StorageBundleName` 已显式提供、`Ref` 指向已声明参数、`Fn::GetAtt` 指向已声明资源 `Primary` 且 `StorageBundleId` 在该类型官方输出清单内。部署成功后经输出 `PrimaryResult` 读取新建集群 ID，也可另经 `Fn::GetAtt` 读取 `CreateTime`、`Description`、`StorageBundleName` 核对创建结果，或用数据源 `DATASOURCE::CloudStorageGateway::StorageBundle` 按该 ID 查询详情；这些属部署期验证，实际取值以部署结果为准，离线校验不等同、不宣称已完成。

## DATASOURCE::CloudStorageGateway::StorageBundle 属性与输出

输入字段均为该数据源资源 `Properties` 下的顶层属性：

- `Properties.StorageBundleId`（string，必填）：要查询的已有网关集群 ID，由调用方提供。
- `Properties.RefreshOptions`（string，可选）：栈更新时数据源的刷新策略。AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新数据源（描述截断），`Always` 的完整说明摘要未给出，完整语义见官方文档。

输出属性（`Fn::GetAtt`）：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`。输出类型摘要未提供，不得猜测，需要时查官方 schema。

注意：`StorageBundleId` 既是必填输入也是输出属性；输入写在 `Properties`，输出经 `Fn::GetAtt` 读取，二者层级不同，输出同名不代表可省略输入。

## DATASOURCE::CloudStorageGateway::StorageBundles 属性与输出

`DATASOURCE::CloudStorageGateway::StorageBundles` 用于查询**已有**网关集群（StorageBundle）的列表，只读、不创建资源，目标集群须已存在。它与上文单集群数据源 `DATASOURCE::CloudStorageGateway::StorageBundle` 是**不同资源类型**：单数类型按必填输入 `StorageBundleId` 查询单个集群，输出 `CreateTime`/`Description`/`StorageBundleId`/`StorageBundleName`；复数类型做列表查询，输出 `StorageBundleIds`/`StorageBundles`。类型名与输出属性名不得混用（`StorageBundleId` ≠ `StorageBundleIds`）。官方来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles 。

输入字段均为该数据源 `Properties` 下的顶层属性，无嵌套配置对象或列表项：

- `Properties.RefreshOptions`（string，可选）：栈更新时数据源的刷新策略。AllowedValues：`Always`、`Never`（逐字一致）。`Never` 表示栈更新时不刷新数据源（官方描述在离线摘要中截断）；`Always` 的完整语义摘要未给出，启用前查官方文档确认。
- 离线官方摘要未列出该类型的必填输入属性，`RefreshOptions` 为公开示例使用的属性。其他查询/过滤字段未被摘要覆盖，需要时先查目标官方 schema（`GetResourceType`）确认字段名与层级后再写入，不得从单数数据源或 API/SDK 参数推断 ROS `Properties` 结构，也不得臆造必填项。

输出属性（`Fn::GetAtt`）：`StorageBundleIds`、`StorageBundles`。

- `StorageBundleIds`：查询到的网关集群 ID 列表，可整体作为输出值，如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleIds"]}`（见下方完整模板示例的 `PrimaryResult`）。
- `StorageBundles`：查询到的网关集群信息列表。离线摘要未给出两个输出的具体类型，也未给出 `StorageBundles` 元素的嵌套字段清单；需要逐项引用其内部字段或确认元素类型时，先查官方 schema/文档，不得凭字段名推断嵌套层级。
- 输出属性不属于 `Properties`；`Fn::GetAtt` 只能以已声明的该数据源逻辑 ID 为目标，不能对参数或伪参数取属性。

## 模板示例（占位符，最短局部）

下例为 `Resources` 节选，演示「数据源查询已有 StorageBundle → Gateway 引用其输出」的依赖与引用方式。逻辑 ID、参数名均为占位符，实际编写时替换为用户指定名称并逐字保留；被 `Ref` 引用的参数须在模板 `Parameters` 中声明。示例仅含必填与条件必填属性，不代填可选默认值，仅证明 JSON 语法与引用结构，不证明可部署；云网关的 `VSwitchId` 等网络参数实际使用前须按官方约束补齐。

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CloudStorageGateway::StorageBundle",
    "Properties": {
      "StorageBundleId": {"Ref": "<集群ID参数>"}
    }
  },
  "<网关逻辑ID>": {
    "Type": "ALIYUN::CloudStorageGateway::Gateway",
    "Properties": {
      "Category": {"Ref": "<类别参数>"},
      "Location": {"Ref": "<位置参数>"},
      "Name": {"Ref": "<名称参数>"},
      "Type": {"Ref": "<类型参数>"},
      "StorageBundleId": {"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}
    }
  }
}
```

输出网关 ID 的表达式：`{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}`。示例因「查询已有集群」场景写入 `StorageBundleId`；实际模板按用户要求与必填/条件必填约束补充属性，用户明确限定清单时以用户清单为准（见「引用与命名通用规则」）。

## StorageBundles 完整模板示例（查询已有网关集群列表）

下例为完整原生 ROS JSON 模板，适用于「只读盘点已有网关集群并输出集群 ID 列表」的场景：仅声明一个数据源资源 `Primary`（`DATASOURCE::CloudStorageGateway::StorageBundles`），其 `Properties.RefreshOptions` 通过 `Ref` 引用 String 参数 `PrimaryRefreshOptions`；输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "StorageBundleIds"]}` 返回查询到的集群 ID 列表，不创建 Gateway。本例的逻辑 ID `Primary`、参数名 `PrimaryRefreshOptions`、输出名 `PrimaryResult` 及上述引用表达式为该公开需求逐字指定，须原样保留，不得改名、加后缀或用其他名称替代；它们也不构成其他场景的默认命名。

输入说明：`PrimaryRefreshOptions` 由调用方提供，不写 `Default`（ROS 以「无默认值」表达必填，调用方必须传值），取值受官方枚举 `Always`/`Never` 约束。本例未写参数级 `AllowedValues` 与 `AssociationProperty`：参数全部由调用方提供时不主动施加额外取值约束，产品级关联值未经官方确认不得臆造（决断规则见「易错点与必要校验」）；可按通用参数规范补充 `Label`、`ParameterGroups` 等控制台元数据。`RefreshOptions` 本身是可选属性，本例因需求明确要求而显式写入；除指定的资源、属性与输出外不添加其他内容，也不代填可选默认值。示例仅证明 JSON 语法与引用结构（离线），云端库存、查询权限、部署与运行时健康只能在部署时确认。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryRefreshOptions": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::CloudStorageGateway::StorageBundles",
      "Properties": {
        "RefreshOptions": {"Ref": "PrimaryRefreshOptions"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "StorageBundleIds"]}
    }
  }
}
```

### 最小条件控制与输出引用模式（占位符）

若用户要求按参数取值启用或跳过该列表查询，在上述完整示例基础上按以下最小模式改动（占位符须替换为用户指定名称并逐字保留，被 `Ref` 引用的参数须在 `Parameters` 中声明；条件化通用规则见「资源关系与典型场景」）：

1. 在 `Conditions` 中声明条件：`"<条件名>": {"Fn::Equals": [{"Ref": "<开关参数>"}, "<启用取值>"]}`，第一操作数为 `Ref`，第二操作数为对应字面值；用户指定操作数顺序时按其要求逐项核对。
2. 数据源资源挂条件：在数据源资源定义中加 `"Condition": "<条件名>"`（与 `Type`、`Properties` 同级），`Properties` 保持 `{"RefreshOptions": {"Ref": "<刷新策略参数>"}}`。
3. 输出挂相同条件：在输出定义中加 `"Condition": "<条件名>"`，`Value` 保持 `{"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleIds"]}`。条件不成立时资源不创建、输出也不评估，避免引用未创建的资源。

最小骨架（`Conditions` / `Resources` / `Outputs` 片段，非完整模板；完整模板仍以上方公开示例为准，占位符须替换为用户指定名称并逐字保留）：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<开关参数>"}, "<启用取值>"]}
  },
  "Resources": {
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::CloudStorageGateway::StorageBundles",
      "Condition": "<条件名>",
      "Properties": {
        "RefreshOptions": {"Ref": "<刷新策略参数>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleIds"]}
    }
  }
}
```

套用前核对输入与适用条件：

- `<开关参数>`、`<刷新策略参数>` 都须在 `Parameters` 中声明（`Type` 为 `String`）并由调用方提供、不写 `Default`；条件化不免除参数声明，`Ref` 仍只能指向已声明参数、已声明资源或支持的 ROS 伪参数。
- 资源的 `Condition` 与 `Type`、`Properties` 同级；输出的 `Condition` 写在 `Outputs` 下对应输出定义内、与 `Value` 同级；条件名与 `Conditions` 中的键逐字一致。
- `RefreshOptions` 仍是可选属性，取值仍受官方枚举 `Always`/`Never` 约束；`Condition` 只决定资源是否创建、输出是否评估，不放宽必填性、枚举与范围约束，也不改变 `Properties` 层级。
- 条件不成立时该数据源不创建、不查询，挂同一条件的输出不评估，故输出须与资源同条件；`Fn::GetAtt` 第一个元素仍是 `Resources` 中已声明的数据源逻辑 ID（被条件化的资源同样须声明），第二个元素 `StorageBundleIds` 属该类型官方输出清单，不得换成单数属性 `StorageBundleId`，也不得对参数或伪参数取属性。


该模式仅在用户要求条件化时使用；上方完整示例按公开需求不含 `Conditions`，不得主动添加。用户要求为每个取值定义条件时，须逐一声明全部条件（含未被引用的条件），与既有条件化规则一致。

## 引用与命名通用规则

- **逻辑 ID 逐字保留**：用户明确指定的资源逻辑 ID 必须原样保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页不固化任何具体场景 ID，示例中的逻辑 ID 仅为占位符，不构成默认命名。
- **逐字保留的范围不止逻辑 ID**：用户明确指定的参数名、输出名、条件名与引用表达式同样原样保留，包括 `Ref` / `Fn::GetAtt` 的目标与属性名、`Fn::Equals` 的操作数顺序。知识库示例即使给出另一种有效写法，也按用户本次指定的写法逐项核对与交付；示例中的名称只服务于该示例，不得当作其他场景的默认命名。
- **占位符与逐字指定名称的区分**：上两条中「示例中的逻辑 ID 仅为占位符」只适用于以 `<...>` 标注的占位片段（见「模板示例（占位符，最短局部）」与「最小条件控制与输出引用模式（占位符）」），套用时替换为用户指定名称并逐字保留；「StorageBundle 新建集群完整模板示例」与「StorageBundles 完整模板示例（查询已有网关集群列表）」中的逻辑 ID、参数名、输出名与引用表达式由对应公开需求逐字指定，在该示例内必须原样使用，不得改成占位符、加后缀或换成其他名称。两类名称都不构成其他场景的默认命名。
- **逐字指定名称的范围补充**：「GatewayLogging 为既有网关启用日志完整模板示例」中的逻辑 ID `Primary`、参数名 `PrimaryGatewayId`/`PrimarySlsLogstore`/`PrimarySlsProject`、输出名 `PrimaryResult` 与引用表达式同样由对应公开需求逐字指定，在该示例内必须原样使用，不构成其他场景的默认命名。题面指定输出使用 `Ref`（如 `{"Ref": "Primary"}`）时按题面表达式交付，不得因其他示例使用 `Fn::GetAtt` 而改写；`Ref` 指向已声明资源合法，与 `Fn::GetAtt` 的合法目标规则分别核对。
- **每个资源显式写出 `Properties`**：用户要求「明示每个资源的 Properties」时，`Resources` 下每个资源都写出 `Properties` 键（与 `Type`、`Condition` 同级），属性值可为字面值或引用表达式；不得因属性可选而整体省略该键，也不得把属性平铺到资源定义顶层。
- **Ref 与 Fn::GetAtt 合法目标分别说明，不得合并**：
  - `Ref`：可引用已声明资源、已声明参数，或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）。
  - `Fn::GetAtt`：只能获取**已声明资源**（含数据源资源）的合法输出属性，不能把参数或伪参数当作被取属性的资源。两个运算符的合法目标集合不同，不得合并或混用。
- **属性补充范围与用户清单优先**：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力仅在写明启用条件时介绍与使用。用户明确指定的资源模式、版本或规格应落实到对应 ROS 属性并显式写入，即使等于服务默认值。用户明确限定资源、参数或属性清单时，逐项按用户清单落实，不擅自增删属性、参数或资源；用户要求参数全部由调用方提供（即必填参数）时，参数定义不写 `Default`：ROS 参数的必填性由「不提供 `Default`」表达，调用方必须传值；不要为此另行添加 `Required` 等未经官方 schema 或通用参数规范确认的参数键。若官方条件必填约束与用户清单冲突（如 Gateway 既未含 `ResourceRegionId` 也未含 `StorageBundleId`），模板仍按用户清单交付，并在交付说明中提示该部署期约束未满足；不得静默添加未授权字段，也不得据此宣称模板可部署。
- **保留既有内容**：产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；用户指定的命名及未授权改动的部分必须保留。
- **未确认字段**：任务必需但摘要未确认的字段，应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；无法确认时明确说明，不写未经核实的参数取值、产品范围或云端部署结果。

## 易错点与必要校验

易错差异：

- 枚举逐字一致：`On_Premise`（下划线）、`Iscsi`（大小写）、`Always`/`Never`；写错大小写或分隔符会导致校验失败。
- `Gateway.Properties.StorageBundleId` 是「可选但条件必填」（无 `ResourceRegionId` 时必填）；数据源的 `StorageBundleId` 恒必填。JSON 可解析不代表满足该约束，需逐项核对。
- `Location` 决定可选字段适用性：`On_Premise` 时 `PublicNetworkBandwidth` 不适用、`GatewayClass`/`VSwitchId` 可忽略；`Cloud` 时 `PublicNetworkBandwidth` 范围 5–200。
- `Category` 文档虽给默认值 `Cloud`，仍属必填，应显式写入；`PostPaid` 默认 `false` 属可选，不主动补。
- 长度约束不互通：`ALIYUN::CloudStorageGateway::StorageBundle` 的 `StorageBundleName` 为 1–60 个字符、`Description` 为 0–128 个字符；Gateway 的 `Description` 为 0–255 个字符。「必要离线检查」第 2 条中的长度约束 0–255 仅指 Gateway 的 `Description`，StorageBundle 创建资源按第 8 条核对。JSON 可解析不代表满足长度约束，需逐项核对。
- `Fn::GetAtt` 属性名必须来自官方输出清单：Gateway 仅 `GatewayId`；数据源为 `CreateTime`/`Description`/`StorageBundleId`/`StorageBundleName`。
- 单数与复数数据源输出清单不同：`StorageBundle` 为 `CreateTime`/`Description`/`StorageBundleId`/`StorageBundleName`；`StorageBundles` 为 `StorageBundleIds`/`StorageBundles`。不得对 `StorageBundles` 取 `StorageBundleId` 等单数属性，也不得对单数数据源取 `StorageBundleIds`；类型名末尾的 `s` 与输出属性名须与该资源自身官方清单逐字对应，漏写或多写 `s` 都会导致引用错误。
- 创建资源与数据源同名不同类：`ALIYUN::CloudStorageGateway::StorageBundle`（新建集群）输入仅 `StorageBundleName`（必填）与 `Description`（可选），没有 `StorageBundleId` 输入；`DATASOURCE::CloudStorageGateway::StorageBundle`（查询已有集群）必填输入为 `StorageBundleId`。两者输出属性名恰好相同（`CreateTime`/`Description`/`StorageBundleId`/`StorageBundleName`），但类型前缀 `ALIYUN::` 与 `DATASOURCE::` 及输入约束不同，`Fn::GetAtt` 仍须按各自资源类型的官方清单分别核对，写模板前逐字核对类型名，不得跨类型套用。
- 术语限定：上文「数据源的 `StorageBundleId` 恒必填」以及把 `CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName` 泛称为「数据源」输出清单的两处表述，仅适用于单数 `DATASOURCE::CloudStorageGateway::StorageBundle`；复数 `DATASOURCE::CloudStorageGateway::StorageBundles` 没有 `StorageBundleId` 输入（离线摘要已确认的输入只有可选 `RefreshOptions`），其输出按上一条与「DATASOURCE::CloudStorageGateway::StorageBundles 属性与输出」章节核对，不得套用单数清单。
- GatewayLogging 三项必填均为 string：`GatewayId`、`SlsLogstore`、`SlsProject` 缺一不可；`SlsProject` 与 `SlsLogstore` 是名称而非 ID，且为两个独立属性，不得合并或互相替代。JSON 可解析不代表满足必填约束，需逐项核对。
- `GatewayLogging.Properties.GatewayId` 是**输入**属性，`Gateway` 的 `GatewayId` 是**输出**属性（经 `Fn::GetAtt` 获取）：名称相同但层级与方向不同，可经 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}` 对接，不得把 GatewayLogging 的输入当作可取属性的输出，也不得对参数或伪参数取属性。
- GatewayLogging 输出未确认：离线摘要「可用输出属性」未列出该类型的 `Fn::GetAtt` 属性，不得据此断言「没有输出」，也不得套用 Gateway 的 `GatewayId` 或 StorageBundle 的输出清单；公开示例按需求用 `{"Ref": "Primary"}`，`Ref` 指向已声明资源本身，与 `Fn::GetAtt` 的合法目标集合不同（见「引用与命名通用规则」）。
- 通用参数元数据（`AssociationProperty`、`Label` 等）按通用模板参数规范编写，见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。本页离线摘要未给两类资源提供产品级 `AssociationProperty` 取值，不得臆造产品特定的关联值。通用规范「所有参数必须添加 `AssociationProperty`」与取值未确认冲突时按此决断：先查官方 schema/文档确认产品级取值；查询临时失败且重试一次后仍不可用时，省略 `AssociationProperty`，保留 `Label` 与 `ParameterGroups` 分组，并在交付说明中注明产品级关联值未确认；省略该控制台元数据不影响 JSON 语法与引用结构的离线检查，不得为凑齐元数据而编造取值。
- 参数元数据的层级与填写范围：`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数定义内（与 `Type`、`Default`、`AllowedValues` 同级），属参数级控制台元数据，不写入资源 `Properties`，也不得凭资源属性名或 API/SDK 参数推断其内部结构；仅按用户明确指定的字段和值填写，不主动补写未要求的元数据键，产品级取值未确认时按上一条决断处理。
- 参数级 `AllowedValues` 区分两种来源：用户明确指定某参数的取值列表时（含自定义选择类参数，其取值并非产品属性枚举），按用户给出的取值与顺序逐字写入，不增删、不改名，不受下句「仅官方枚举」限制；自行主动添加的 `AllowedValues` 属可选增强，仅可复用官方已给出的属性枚举（如 `Location` 的 `Cloud`/`On_Premise`、`Type` 的 `File`/`Iscsi`），官方未枚举取值的属性（如 `Category`）不得编造参数级取值列表。用户未要求且参数全部由调用方提供时可不写 `AllowedValues`，避免对调用方取值施加额外约束。

必要离线检查（逐项核对）：

1. 模板 JSON 语法可解析；完整模板的 `ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. 必填属性齐全；属性名、类型、枚举（`Location`、`Type`、`RefreshOptions`）、范围（`PublicNetworkBandwidth` 5–200）、长度（`Description` 0–255）符合官方 schema，枚举拼写精确。
3. Gateway 未写 `ResourceRegionId` 时，检查 `StorageBundleId` 已提供；若用户明确限定的属性/参数清单排除了该字段，按用户清单交付，并在交付说明中提示此部署期约束未满足（见「引用与命名通用规则」）。
4. 引用表达式：`Ref` 目标为已声明资源/参数/支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其可用输出列表中；用户指定逻辑 ID 逐字保留。
5. 资源/输出上的 `Condition` 名称已在 `Conditions` 中声明；引用被条件化资源属性的表达式应置于匹配的条件下；用户要求声明的条件全部存在（含未被引用的条件）。
6. 若环境未提供 `aliyun_api`/`ros_stack` 在线工具，`ValidateTemplate` 无法执行：完成本节离线检查，并在交付说明中注明未做在线校验。离线校验只证明语法与引用正确，不等同于云端验证：库存、权限、部署与运行时健康未经部署验证，不得宣称已验证。
7. 数据源输出引用配对：`Fn::GetAtt` 的第一个元素是已声明资源的逻辑 ID（逐字保留用户指定名称），第二个元素在该资源类型的官方输出清单内；复数与单数数据源的清单分别核对，不混用。
8. 新建 StorageBundle 时：`Properties.StorageBundleName` 已显式提供（字面值或 `Ref` 已声明参数）且满足 1–60 个字符与官方字符集（截断部分先查 schema）；如写 `Description` 则为 0–128 个字符；`Fn::GetAtt` 第二元素限 `CreateTime`/`Description`/`StorageBundleId`/`StorageBundleName`，不得换成复数数据源的 `StorageBundleIds`/`StorageBundles`。
9. 启用网关日志时：`GatewayLogging` 的 `Properties.GatewayId`、`Properties.SlsLogstore`、`Properties.SlsProject` 三项均已显式提供（字面值或 `Ref` 已声明 String 参数）且均为 string；输出表达式按用户指定逐字核对（如 `{"Ref": "Primary"}`），`Ref` 目标为已声明资源；若对本资源使用 `Fn::GetAtt`，第二元素须先经官方 schema 确认（摘要未列出），未确认前不写。

## 查询顺序与重试

1. 先读本页与随任务提供的离线官方摘要，直接取用已核实的字段与约束。
2. 字段未覆盖、说明截断或版本存疑时，先查官方 schema 与文档，确认后再写入模板：资源 schema 用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；若环境未提供 `aliyun_api`、只有 API 元数据/文档工具 `aliyun_api_doc`，改用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")`。文档搜索用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不够时再用 `web_fetch` 获取完整官方文档。
3. 元数据查询（如 `GetResourceType`）返回「临时不可用」时，短暂等待后重试同一调用一次；仍失败则报告临时故障，不得据此判定 API 或资源类型不受支持。
4. 文档搜索出现网络/DNS 临时错误（如 name resolution 失败）时同样至多重试一次，优先使用已提供的离线官方产品知识，避免重复无效搜索；仍失败则按已核实来源编写并显式标注未确认项，不臆造取值。
5. 摘要中被截断、启用前须查官方 schema/文档确认的字段：`Name` 完整命名规则、`Category` 允许值、`GatewayClass` 云上取值、`VSwitchId` 的「同一…」网络约束、`ReleaseAfterExpiration` 的 `false` 语义、`PublicNetworkBandwidth` 其余配置说明、`RefreshOptions` 的完整语义、数据源输出属性类型。
6. 数据源选型与核对顺序：先判断需要「单个已知集群」还是「集群集合」→ 选定单数 `StorageBundle` 或复数 `StorageBundles` → 查该类型的官方输出清单 → 再写 `Fn::GetAtt`；不要先写表达式再反找属性，也不要跨类型套用属性名。
7. `StorageBundles` 数据源未确认项：离线摘要仅确认 `RefreshOptions`（含 `Always`/`Never` 枚举）与输出属性名 `StorageBundleIds`、`StorageBundles`；其他过滤输入、输出类型与列表元素结构未覆盖，引用前须按第 2 条工具顺序查官方 schema，临时失败按第 3、4 条至多重试一次并标注未确认项。
8. `ALIYUN::CloudStorageGateway::StorageBundle` 创建资源未确认项：`StorageBundleName` 的完整允许字符集与起始字符要求（摘要截断）、输出属性类型，以及其他部署模式的条件必选项；启用前按第 2 条工具顺序查官方 schema，临时失败按第 3、4 条至多重试一次并标注未确认项，不得据临时失败判定资源类型不受支持。
9. `ALIYUN::CloudStorageGateway::GatewayLogging` 未确认项：离线摘要仅确认三个必填 string 属性 `GatewayId`、`SlsLogstore`、`SlsProject`，「可用输出属性」未列出任何属性；输出属性名与类型、其他部署模式的条件必选项、名称长度/字符集约束均须按第 2 条工具顺序查官方 schema（`GetResourceType` 的 `ResourceType` 传 `ALIYUN::CloudStorageGateway::GatewayLogging`），临时失败按第 3、4 条至多重试一次并标注未确认项，不得据临时失败判定资源类型不受支持，也不得把「摘要未列出」写成「产品无输出」。
