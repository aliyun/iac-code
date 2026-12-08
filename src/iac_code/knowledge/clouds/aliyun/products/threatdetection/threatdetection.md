# 云安全中心（ThreatDetection）ROS 产品参考

本页适用于在阿里云 ROS 原生模板（JSON/YAML）中编写与离线复核云安全中心（Security Center，产品目录 threatdetection）相关资源，覆盖资源 `ALIYUN::ThreatDetection::Instance` 与数据源 `DATASOURCE::ThreatDetection::Instances`。字段、必填、枚举、区间、步长、条件联动与输出均依据官方 ROS 资源文档的离线 GetResourceType 属性摘要逐项核对（来源见文末「官方来源」）。本页仅支撑模板生成与离线校验，不表示云端库存、配额、账号权限、部署结果或运行时健康已验证。本页地址：`knowledge://clouds/aliyun/products/threatdetection/threatdetection.md`。

> 离线摘要中部分说明被截断（下文以「截断」标注）。凡涉及未覆盖字段、版本语义或截断的启用条件，写入模板前应查询对应官方文档（文末 URL）或 ROS `GetResourceType` 确认；无法确认时在交付说明中注明，不得臆造取值或产品支持范围。

## 资源与数据源导航

| 类型 | 类别 | 用途 |
| --- | --- | --- |
| `ALIYUN::ThreatDetection::Instance` | 资源 | 创建（购买）并管理云安全中心付费实例；必填 `PaymentType`、`VersionCode`，其余为可选模块/容量/续费字段，多数受开关或付费方式的条件约束 |
| `DATASOURCE::ThreatDetection::Instances` | 数据源 | 只读查询已有云安全中心实例，不创建实例；输出供模板其他部分（其他资源属性、`Outputs`）引用 |

- 两者均声明在模板 `Resources` 下，属性写入各自 `Properties`；数据源查询结果经 `Fn::GetAtt` 获取。
- 离线摘要未列出 `ALIYUN::ThreatDetection::Instance` 的前置依赖资源，不要为其虚构依赖（如网络类资源）。
- 数据源查询的是已有实例；摘要未核实其与同栈新建实例之间的读取时序，不要假定数据源能读到刚创建的同栈实例。是否新建实例、过滤方式与查询时机属任务编排选择，不能推广为产品全局限制。

相关 Wiki 页（通用 ROS 知识；本页只覆盖云安全中心产品字段）：

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：通用模板编写与结构知识。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、Label、参数分组等参数元数据规范。

## 模板编写通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` 与 `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用文档示例名称替代。该规则优先于本页任何示例命名；本页占位符不是固定 ID，不固化任何具体场景的逻辑 ID。
- 用户指定的命名及未授权改动的部分必须保留；本页资源类型约束只适用于本次涉及的资源，不据此删除模板中既有的非目标资源。
- 最小填充：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `RenewalStatus` 默认 `ManualRenewal`，非用户要求或条件触发时不显式写入）。本页介绍的可选能力仅在用户要求或满足启用条件时写入。
- 用户以文字明确指定的版本、规格、付费方式等，必须落实到对应 ROS 属性并显式写入，即使等于服务默认值。
- 每个资源显式声明 `Properties`（全部可选时写空对象）；仅使用用户要求范围内的资源与输出，不擅自增补。
- 参数元数据 `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写，不得放到资源层级。
- 保留精确字段名、类型、枚举、范围与嵌套关系；常用嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 任务必需但本页未确认的字段，应查询目标官方 schema（见「字段查询顺序与临时故障处理」）；仍无法确认时在交付中明确说明，不得虚构取值。

### 引用规则：Ref 与 Fn::GetAtt（分别说明，不可合并）

- `Ref` 的合法目标：已声明的资源（`Resources`）、已声明的参数（`Parameters`），或支持的 ROS 伪参数（具体清单以官方 ROS 文档为准）。形式：`{"Ref": "<参数名 / 资源逻辑ID / 伪参数>"}`。对资源使用 `Ref` 的返回值语义若离线摘要未覆盖，应查官方 schema 确认；获取具名属性值优先用 `Fn::GetAtt` 配合各类型输出清单。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法（文档列出的）输出属性；第一个元素必须是已声明资源的逻辑 ID，第二个元素必须在该资源的输出属性集合内。不能把参数或伪参数作为被取属性的资源。形式：`{"Fn::GetAtt": ["<资源逻辑ID>", "<输出属性名>"]}`。
- 两个运算符的合法目标集合不同，不得合并为同一组目标或混用。

## ALIYUN::ThreatDetection::Instance（实例资源）

下列属性均直接位于 `Resources.<逻辑ID>.Properties` 顶层，为平铺字段；离线摘要未提供嵌套配置对象或列表项。除 `Period`、`RenewPeriod` 为 integer 外，其余属性均为 string，区间型数值须以字符串写入。官方描述中出现的购买接口参数名（`honeypot_switch`、`sas_cspm_switch`、`vul_switch`、`Threat_analysis` 等）对应本资源 `Properties` 下同名驼峰开关属性，不是额外嵌套层级；不得凭字段名或 API/SDK 参数推断 ROS 层级。

### 必填属性

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `PaymentType` | string | 付费方式。AllowedValues 为两组别名，须逐字使用：后付费系 `PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`POSTPAY`、`postPaid`；预付费（包年包月）系 `Subscription`、`PrePaid`、`PrePay`、`Prepaid`、`PREPAY`、`prePaid`。常用 `Subscription`（预付费）与 `PayAsYouGo`（按量付费）。 |
| `VersionCode` | string | 版本代码。AllowedValues：`level2`、`level8`、`level7`、`level3`、`level10`。其中 `level2` 为企业版，`level3` 为高级版，`level7` 为防病毒版，`level8` 为旗舰版，`level10` 表示仅购买增值服务。 |

### 条件必填与计费相关约束

- `Period`（integer，可选）：预付费周期，单位月；按年付费产品须填 12 的整数倍。官方说明创建预付费实例时必须设置，即 `PaymentType` 取包年包月系别名时 `Period` 为条件必填。
- `RenewalStatus`（string，可选）：自动续费状态，AllowedValues `AutoRenewal`（自动续费）/ `ManualRenewal`（手动续费），官方默认 `ManualRenewal`，默认值不必主动写入。设为 `AutoRenewal` 时必须同时设置：
  - `RenewPeriod`（integer）：自动续费周期，官方描述单位为月。
  - `RenewalPeriodUnit`（string）：自动续费周期单位，AllowedValues `M`（月）/ `Y`（年）。
- `ProductType`（string，可选）：产品类型；仅中国站需要设置为 `sas`，国际站无需设置。
- `ModifyType`（string，可选）：变配类型，AllowedValues `Upgrade`（升配）/ `Downgrade`（降配）。

### 模块开关与购买联动

数量/容量模块须先开启对应开关才可购买；开关与数量字段均为 string，区间与步长须同时满足：

| 开关属性（AllowedValues） | 受控属性 | 区间 / 步长 | 条件说明 |
| --- | --- | --- | --- |
| `HoneypotSwitch`（`"1"` 是 / `"2"` 否） | `Honeypot` | [20,500] | 云蜜罐授权数，开启云蜜罐时才可购买，20 个起购 |
| `SasCspmSwitch`（`"0"` 否 / `"1"` 是） | `SasCspm` | [1000,9999999999] | 云平台配置检查扫描次数，需 `SasCspmSwitch="1"` 才可购买 |
| `VulSwitch`（`"0"` 否 / `"1"` 是） | `VulCount` | [20,100000000] | 漏洞修复次数，需 `VulSwitch="1"`；且 `VulSwitch="1"` 仅当 `VersionCode` 为 `level7` 或 `level10` 时允许购买（其余版本限制文本截断，以官方文档为准） |
| `ThreatAnalysisSwitch`（`"0"` 否 / `"1"` 是） | `ThreatAnalysis` | [0,9999999999] | 威胁分析日志存储容量，开启后才可购买，步长 10 |
| `SasSdkSwitch`（`"0"` / `"1"`） | `SasSdk` | [10,9999999999]，单位万次 | 恶意文件检测次数，设为 `"1"` 才可购买，步长 10 |
| `SasWebguardBoolean`（`"0"` 否 / `"1"` 是） | `SasWebguardOrderNum` | 摘要取值描述为 `0`（否）/ `1`（是），与「授权数」语义不符，未给 AllowedValues | 网页防篡改开关与授权数；取值与启用关系使用前核对官方文档 |

### 其他可选属性（按需启用）

仅在用户要求或条件满足时填写，不主动补齐可选默认值。下列字段均为 string：

| 属性 | 说明与取值约束 |
| --- | --- |
| `BuyNumber` | 授权服务器数量。 |
| `VCore` | 核数。 |
| `RaspCount` | 应用防护授权数，范围 [1,100000000]。 |
| `ContainerImageScan` | 容器镜像安全扫描，范围 [0,200000]，步长 20（只能填 20 的倍数）。 |
| `ContainerImageScanNew` | 容器镜像安全扫描（新），范围 [0,200000]，步长 20；与 `ContainerImageScan` 并存且摘要描述一致，选用哪个以用户要求或官方文档为准。 |
| `SasAntiRansomware` | 防勒索容量，单位 GB，范围 [0,9999999999]，步长 10（只能填 10 的倍数）。 |
| `SasSlsStorage` | 日志分析存储容量，单位 GB，范围 [0,600000]，步长 10（只能填 10 的倍数）。 |
| `SasSc` | 安全大屏：`"true"` / `"false"`（字符串字面量，非布尔）。 |

### 输出属性（Fn::GetAtt）

常用输出为 `InstanceId`（实例 ID）、`CreateTime`（创建时间）。完整可用输出属性集合（据官方摘要核对）：

```
BuyNumber, ContainerImageScan, ContainerImageScanNew, CreateTime, Honeypot,
HoneypotSwitch, InstanceId, PaymentType, RaspCount, RenewPeriod,
RenewalPeriodUnit, RenewalStatus, SasAntiRansomware, SasCspm, SasCspmSwitch,
SasSc, SasSdk, SasSdkSwitch, SasSlsStorage, SasWebguardBoolean,
SasWebguardOrderNum, ThreatAnalysis, ThreatAnalysisSwitch, VCore, VersionCode,
VulCount, VulSwitch
```

- 对该资源使用 `Fn::GetAtt` 只能取上述清单中的属性，最短结构示例：`{"Fn::GetAtt": ["<实例资源逻辑ID>", "InstanceId"]}`。
- `InstanceId` 是该资源的输出属性，不是创建时的输入 `Properties`。
- 该资源 `Ref` 的返回值未在离线摘要中给出，需要时核对官方文档。

## DATASOURCE::ThreatDetection::Instances（实例查询数据源）

用于查询已有云安全中心实例，供模板其他部分（`Outputs`、其他资源属性）引用。

### 输入属性（Properties 顶层，均可选）

- `InstanceId`（string，可选）：按单个实例 ID 过滤查询（摘要原文 “The first ID of the resource”）。过滤值可来自已声明参数（`Ref`）。
- `RefreshOptions`（string，可选）：栈更新时数据源的刷新策略。`Always` 在每次栈更新时刷新，`Never` 在栈更新时不刷新，默认 `Never`。
- 不需要过滤时 `Properties` 可为空对象；用户未要求时不主动填写 `RefreshOptions` 等字段。

### 输出属性（Fn::GetAtt）

- `InstanceIds`：查询到的实例 ID 列表。
- `Instances`：查询到的实例信息列表。列表项内部子字段与嵌套结构未在离线摘要中覆盖；引用具体子字段前先查官方数据源文档或 ROS `GetResourceType` 确认完整属性路径，不得凭字段名或 API/SDK 返回值推断列表项结构。
- `InstanceIds` / `Instances` 是输出，不是输入 `Properties`，不能当输入写。

## 典型场景：声明实例并查询已有实例

以下模板声明预付费云安全中心实例，并按调用方提供的实例 ID 查询另一个已存在的实例。版本和购买月数由调用方提供。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "VersionCode": {
      "Type": "String",
      "AllowedValues": [
        "level2",
        "level8",
        "level7",
        "level3",
        "level10"
      ]
    },
    "SubscriptionMonths": {
      "Type": "Number"
    },
    "ExistingInstanceId": {
      "Type": "String"
    }
  },
  "Resources": {
    "SecurityCenter": {
      "Type": "ALIYUN::ThreatDetection::Instance",
      "Properties": {
        "PaymentType": "Subscription",
        "VersionCode": {
          "Ref": "VersionCode"
        },
        "Period": {
          "Ref": "SubscriptionMonths"
        }
      }
    },
    "ExistingSecurityCenter": {
      "Type": "DATASOURCE::ThreatDetection::Instances",
      "Properties": {
        "InstanceId": {
          "Ref": "ExistingInstanceId"
        }
      }
    }
  },
  "Outputs": {
    "CreatedInstanceId": {
      "Label": "创建的实例 ID",
      "Value": {
        "Fn::GetAtt": [
          "SecurityCenter",
          "InstanceId"
        ]
      }
    },
    "ExistingInstanceIds": {
      "Label": "查询到的实例 ID",
      "Value": {
        "Fn::GetAtt": [
          "ExistingSecurityCenter",
          "InstanceIds"
        ]
      }
    }
  }
}
```

要点：

- `VersionCode` 和 `ExistingInstanceId` 用 String 参数传入，`SubscriptionMonths` 用 Number 参数传入整数月数。
- 数据源 `InstanceId` 过滤值也可来自已声明参数：`{"Ref": "<已声明参数名>"}`；若改用 `Fn::GetAtt` 取同栈新建实例的 `InstanceId` 作过滤值，查询时序未经核实，不要假定能读到刚创建的实例。
- 改为按量付费时省略 `Period`。其他防护模块按需要购买。

## 易错差异

- 开关值域不一致：`HoneypotSwitch` 用 `"1"`/`"2"`（`"2"` 表示关闭）；`SasCspmSwitch`、`SasSdkSwitch`、`SasWebguardBoolean`、`ThreatAnalysisSwitch`、`VulSwitch` 用 `"0"`/`"1"`；`SasSc` 用字符串 `"true"`/`"false"`。不要互相套用，也不要写成布尔或整数类型。
- 类型易错：数量/容量类字段（如 `BuyNumber`、`Honeypot`、`VulCount`、`SasSlsStorage`）在 ROS 中为 string，仅 `Period`、`RenewPeriod` 为 integer；区间型数值以字符串写入，不要按 API/SDK 参数类型推断 ROS 类型。
- 输入 vs 输出：`InstanceId` 对实例资源是输出（`Fn::GetAtt`），对数据源是输入 `Properties`（过滤）；`InstanceIds` / `Instances` 仅是数据源输出。
- 枚举大小写与取值：`PaymentType` 存在多种大小写别名，按 AllowedValues 逐字使用，不要自造其他写法；`VersionCode`、各开关与 `RefreshOptions` 同样须严格落在允许值内。
- 区间与步长须同时满足：`ContainerImageScan` / `ContainerImageScanNew` 须为 [0,200000] 内 20 的倍数；`SasAntiRansomware`、`SasSlsStorage` 须为 10 的倍数；各字段须落在给定区间。
- 条件必填漏写：预付费漏 `Period`；`RenewalStatus=AutoRenewal` 漏 `RenewPeriod` / `RenewalPeriodUnit`；模块开关未启用却写对应数量/容量；`VulSwitch="1"` 但 `VersionCode` 非 `level7` / `level10`。
- 站点差异：`ProductType` 仅中国站设 `sas`，国际站不设。
- 截断或存疑字段臆断：`level8` / `level10` 语义、`SasSdk` / `ThreatAnalysis` / `VulCount` 等截断的启用条件、`SasWebguardOrderNum` 取值描述与含义不符、`Instances` 列表项结构未给全时，须查官方 schema，不得臆造。

## 离线校验清单

- 模板为合法 JSON，`ROSTemplateFormatVersion` 等结构合法；仅包含用户要求的资源与输出，不新增未要求的资源，未删除既有非目标资源。
- 资源类型名、属性名与枚举值与官方文档一致；必填属性（`PaymentType`、`VersionCode`）齐全且取值在 AllowedValues 内。
- 条件必填按触发条件补齐：预付费 → `Period`；`AutoRenewal` → `RenewPeriod` + `RenewalPeriodUnit`；模块数量/容量 → 对应开关启用；`VulSwitch="1"` → `VersionCode` 为 `level7` 或 `level10`。
- 区间、步长、枚举逐项核对。
- `Ref` / `Fn::GetAtt` 目标逐项符合上文引用规则；用户明确指定的逻辑 ID、参数名、输出名与引用目标逐字保留。
- 仅写入用户要求/必填/条件必填属性，未擅自补可选默认值；未确认字段已查官方 schema 或已在交付说明中注明。
- 本清单仅覆盖模板生成与离线校验，不验证云端库存、权限、部署或运行时健康。

## 字段查询顺序与临时故障处理

1. 优先使用本页与离线官方产品摘要核对类型、必填、枚举、范围与输出属性；通用模板结构与参数规范见「资源与数据源导航」中的相关 Wiki 页。
2. 未覆盖或截断的字段（如 `Instances` 子字段或 `Ref` 返回值），查询目标资源 schema，按环境实际提供的工具选择：工具列表含 `aliyun_api` 时用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型名>"})`；部分环境不提供 `aliyun_api`、仅有 API 元数据工具 `aliyun_api_doc`，则用它查询同一接口（调用形如 `{"product": "ros", "action": "GetResourceType", "version": "2019-09-10", "detail": "summary"}`，`detail` 可取 `summary` 或 `full`）；也可直接查阅文末官方资源文档 URL。ROS 资源类型是全局资源，`GetResourceType` 查询结果与地域无关，不要遍历地域。若所需工具不在当前工具列表，改用本页已逐项核实的离线约束继续生成模板，并按「离线校验清单」做离线 JSON 解析校验；工具缺失不代表 API 或资源类型不受支持。
3. 文档搜索用 `aliyun_doc_search`（ROS 文档传 `category_id=28850`）；摘要不够时用 `web_fetch` 获取完整官方文档。
4. `GetResourceType` 元数据临时不可用（如提示 temporarily unavailable）时，短暂等待后原样重试同一调用一次；仍失败则按临时故障如实报告，不得据此判定 API 或资源类型不受支持。此时可改用本页已逐项核实的离线约束继续生成模板，并在交付说明中注明哪些字段未能在线复核；不得因临时故障臆造取值或跳过必填/条件必填核对。
5. 文档搜索出现域名解析失败（如 `Temporary failure in name resolution`）等临时网络错误时，可重试或改用离线官方知识与官方 URL，不要因搜索失败而填写未核实取值，也不得视为文档不存在。
6. 线上官方文档与离线摘要不一致时，以官方文档为准并注明差异。

## 官方来源

- `ALIYUN::ThreatDetection::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-threatdetection-instance
- `DATASOURCE::ThreatDetection::Instances`：https://help.aliyun.com/zh/ros/developer-reference/datasource-threatdetection-instances

本页字段约束来自随任务提供的离线 ROS 资源目录与 GetResourceType 属性摘要（出处即上述官方 URL）。摘要中截断的说明（如 `level8`/`level10` 版本名、`SasSdk`/`ThreatAnalysis` 购买前置、`SasWebguardOrderNum` 取值语义、`RefreshOptions` 的 `Always` 细节、`Instances` 嵌套子字段）在需要时查询对应官方文档或 ROS `GetResourceType`。
