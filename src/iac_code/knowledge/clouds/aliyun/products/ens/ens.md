# 边缘节点服务 ENS（ROS 资源知识）

本页地址：`knowledge://clouds/aliyun/products/ens/ens.md`。适用于编写与复核涉及 `ALIYUN::ENS::Instance`（创建 ENS 实例）和 `DATASOURCE::ENS::Instance`（查询已有 ENS 实例）的阿里云原生 ROS 模板。本页约束仅适用于这两个资源类型，不得推广为其他产品或资源的全局限制。字段约束依据离线提供的官方 ROS 资源目录与 GetResourceType 属性摘要核对；通用 ROS 模板结构与最佳实践见 `knowledge://clouds/aliyun/products/ros/ros-template.md`。本页仅支撑模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

本页另收录 `ALIYUN::ENS::NetworkAclAssociation`（把已有网络 ACL 关联到 ENS 网络）的输入约束、依赖、唯一输出、条件控制与完整示例，见「ALIYUN::ENS::NetworkAclAssociation（关联网络 ACL）」一节；该节约束仅适用于这一资源类型，前述实例与数据源两节的字段约束不适用于它，各节约束也不因此互相推广。网络 ACL 与网络资源自身的创建类型不在离线摘要内，需要声明时先查官方资源目录。

## 导航

- 资源关系、依赖与最短结构示例：见「资源关系与最小使用场景」。
- 输入约束与可引用输出：见「ALIYUN::ENS::Instance（创建实例）」「DATASOURCE::ENS::Instance（查询实例）」两节。
- 网络 ACL 关联资源的输入约束、依赖与唯一输出：见「ALIYUN::ENS::NetworkAclAssociation（关联网络 ACL）」。
- 条件控制与输出引用的最小片段、完整 ROS JSON 示例：见该节「条件控制与输出引用（最小片段）」「完整示例（原生 ROS JSON）」。
- 命名、引用与修改边界：见「引用、命名与模板生成通用规则」。
- 易错差异：见「易错差异」。
- 工具选择、查询顺序与临时失败处理：见「查询顺序与工具选择」。
- 交付前检查：见「必要校验」。
- 官方出处：见「官方来源」。

## 查询顺序与工具选择

1. 先读本页的离线官方字段摘要；通用 ROS 规则读 `knowledge://clouds/aliyun/products/ros/ros-template.md`。任务所需字段（必填属性、取值约束、输出清单）已被本页覆盖，且无冲突、无影响使用的截断时，直接据此生成模板，不再发起确认性在线查询，避免多余调用与 token 消耗。
2. 仅当需要精确 schema（未覆盖字段、嵌套子字段、版本差异、与本页冲突，或截断描述影响必填语义）时，查询 `GetResourceType` 并指定目标资源类型（如 `ALIYUN::ENS::Instance`）：工具清单含 `aliyun_api` 时用 `aliyun_api`（product `ros`，action `GetResourceType`，参数 `ResourceType`）；否则用 `aliyun_api_doc`（product `ROS`，action `GetResourceType`）。使用示例与语义确认用 `aliyun_doc_search` 或文末官方来源 URL；URL 仅记录出处，不需要网络访问。
3. 临时失败重试：元数据临时不可用、文档搜索域名解析失败等临时故障，短暂等待后将同一调用重试一次；仍失败则如实报告临时失败，立即改用本页离线知识继续交付，并在交付说明中列出未能在线核实的字段；不得把 API 当作不支持，不得循环重试或换参数、换 action 反复试探。离线/隔离环境中网络工具可能整体不可用，直接依据本页完成模板。
4. 工具清单可能只有 `aliyun_api_doc`/`aliyun_doc_search` 而没有 `aliyun_api`：此时无法执行在线 `ValidateTemplate`，改为本地校验，并在交付说明中明确未做在线校验。
5. 涉及 `ALIYUN::ENS::NetworkAclAssociation` 时，`NetworkAclId`、`NetworkIds` 的必填性、列表长度约束与唯一输出 `NetworkAclId` 已被本页离线摘要覆盖，直接据此生成；只有需要 ENS 网络侧的创建类型、`NetworkIds` 元素级 schema、`Ref` 返回值或其他部署模式的条件必填项时才发起 `GetResourceType` 或文档查询，并按第 3 条的重试上限处理，不为已覆盖字段做确认性调用。

## 资源关系与最小使用场景

- `ALIYUN::ENS::Instance` 在 `EnsRegionId` 指定的 ENS 区域中，使用 `ImageId` 指定的镜像与 `InstanceType` 指定的规格创建预付费实例；`PaymentType` 仅支持 `Subscription`，与必填的 `Period` 配套；可通过 `VSwitchId` 接入已有交换机。摘要未包含 ENS 网络侧资源类型，需要声明网络资源时先查询官方资源目录。
- `ALIYUN::ENS::NetworkAclAssociation` 只建立关联关系：`Properties.NetworkAclId` 指向已有网络 ACL，`Properties.NetworkIds` 是 1–30 个已有 ENS 网络的 ID 列表，两个属性均必填；它不创建 ACL、网络或实例，网络侧资源须先存在（模板外已有资源由参数传入 ID，同栈资源用 `Ref` 建立依赖）。离线摘要已覆盖该关联资源；网络 ACL 与网络（Network）本体的创建资源类型仍未覆盖，需要声明网络侧创建类型时先查询官方资源目录，不得臆造类型名。
- `DATASOURCE::ENS::Instance` 按 `Properties.InstanceId` 查询单个已存在的 ENS 实例，只读，不创建资源；可与实例资源同栈使用，其输出可供其他资源或 `Outputs` 引用。
- 同栈查询刚创建的实例时，数据源 `Properties.InstanceId` 用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 获取（`InstanceId` 在实例输出清单内）；查询模板外已有实例时，`InstanceId` 由已声明参数或字面量提供。`Ref` 已声明资源会自动建立依赖，无需额外确认；但 `Ref` 对 `ALIYUN::ENS::Instance` 的返回值未被离线摘要覆盖，需要把该返回值作为值使用时先查目标官方 schema 确认，不得假定其返回 `InstanceId`。
- 两类资源都必须显式声明 `Properties`，必填属性不得省略；`Fn::GetAtt` 只能使用目标资源自身类型的输出清单，不得混用。
- 最小场景：调用方提供参数 → `Resources` 声明实例资源（7 个必填属性均可用 `Ref` 引用对应参数）→ `Outputs` 用 `Fn::GetAtt` 取该资源的输出属性 → 如需查询已有实例再声明数据源资源。以下为占位符最短局部示例，实际模板必须逐字使用用户指定的逻辑 ID 与参数名，占位符不是交付要求：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::ENS::Instance",
      "Properties": {
        "DataDiskSize": {"Ref": "<Number参数>"},
        "EnsRegionId": {"Ref": "<String参数>"},
        "ImageId": {"Ref": "<String参数>"},
        "InstanceType": {"Ref": "<String参数>"},
        "Period": {"Ref": "<Number参数>"},
        "Quantity": {"Ref": "<Number参数>"},
        "SystemDiskSize": {"Ref": "<Number参数>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {"Value": {"Fn::GetAtt": ["<实例逻辑ID>", "ImageId"]}}
  }
}
```

同栈追加数据源资源（占位符局部示例）：

```json
{
  "Type": "DATASOURCE::ENS::Instance",
  "Properties": {
    "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
  }
}
```

- 仅查询已有实例时，只声明数据源资源，`InstanceId` 用 `Ref` 已声明参数传入，输出取数据源自身清单内的属性（如 `ImageId`）。
- 需要按开关条件化创建时，在 `Conditions` 中定义条件（如 `{"Fn::Equals": [{"Ref": "<参数名>"}, "<取值>"]}` 比较参数引用与字面值），并在资源与输出上声明同名 `Condition`；条件名与取值由用户指定。引用条件资源输出的输出项应挂同一条件，避免条件不成立时输出悬空。

## ALIYUN::ENS::Instance（创建实例）

### 必填属性（Properties）

7 个均须显式声明；括号内为对应 ROS 参数类型建议。

| 属性 | 类型 | 约束与说明 |
| --- | --- | --- |
| DataDiskSize | integer（Number） | 官方摘要在该条目下给出 20–500 GB 范围及“使用自定义镜像时磁盘容量须大于镜像”的提示，但描述原文写作 "Disk size of the system disk"，与字段名不一致，疑似上游文案复用或错位；范围与提示按来源记录于本条目，精确语义使用前按目标官方 schema 核实，不得自行把约束转挂到 SystemDiskSize。 |
| EnsRegionId | string（String） | ENS 区域 ID；字段名是 EnsRegionId，不是 RegionId。摘要未枚举取值，使用前查询 ENS 官方区域文档。 |
| ImageId | string（String） | 创建 ENS 实例所用镜像 ID。 |
| InstanceType | string（String） | 须为 ENS 支持的实例规格；目标区域的可用规格以官方核对为准。 |
| Period | integer（Number） | 预付费时长，单位月；取值 1–9 或 12；官方默认值 1。必填属性，须显式写入，不得依赖默认值省略。 |
| Quantity | integer（Number） | 创建实例数量。摘要未给出范围，需要时查询官方 schema。 |
| SystemDiskSize | integer（Number） | 系统盘大小。摘要未给出取值范围；与 DataDiskSize 是两个独立必填字段，不得互相替代。 |

### 常用可选属性（按需启用，不主动补齐默认值）

| 属性 | 类型 | 约束与启用条件 |
| --- | --- | --- |
| AutoRenew | string | 是否自动续费；取值 "True"、"False"（字符串而非布尔）；官方默认 "False"。 |
| AutoRenewPeriod | integer | 自动续费时长；取值 1、2、3、6、12；官方默认 1；与 AutoRenew 配合使用，摘要中生效条件描述截断，完整条件以官方 schema 为准。 |
| HostName | string | 实例主机名。 |
| InstanceName | string | 实例名称。 |
| InternetChargeType | string | 带宽计费方式；取值 95BandwidthByMonth、PayByBandwidth4thMonth。 |
| IpType | string | IP 类型；取值 ipv4、ipv6、ipv4Andipv6；官方默认 ipv4。 |
| KeyPairName | string | SSH 密钥对名称。 |
| Password | string | 实例密码；须至少包含特殊字符、小写字母、大写字母、数字中的 3 类。 |
| PaymentType | string | 付费类型；仅支持 Subscription（预付费）。 |
| PrivateIpAddress | string | 实例私网 IP 地址。 |
| UniqueSuffix | boolean | 是否为 HostName 指定的主机名与 InstanceName 指定的实例名自动追加顺序后缀；仅作用于主机名/实例名，不改变 ROS 逻辑 ID；摘要描述截断，完整语义以官方文档为准。 |
| UserData | string | 传入实例的用户数据；长度 1–16KB 字符；摘要要求不做 base64 预编码；后续描述截断，需传 base64 内容时查询官方 schema 确认处理方式。 |
| VSwitchId | string | 创建 ENS 实例所用已有交换机 ID。 |

### 可引用输出（Fn::GetAtt 属性）

AutoRenew、AutoRenewPeriod、DataDiskSize、EnsRegionId、HostName、ImageId、InstanceId、InstanceName、InstanceType、InternetChargeType、IpType、KeyPairName、PaymentType、Period、PrivateIpAddress、PrivateIps、PublicIps、Quantity、SystemDiskSize、UniqueSuffix、UserData、VSwitchId。

- `ImageId`、`InstanceId` 均为合法 `Fn::GetAtt` 目标；`InstanceId` 可用于 `DATASOURCE::ENS::Instance` 的 `InstanceId` 属性或其他资源引用。
- `InstanceId`、`PrivateIps`、`PublicIps` 为仅输出属性，不是输入 `Properties`；`Password` 不在输出清单中，不能通过 `Fn::GetAtt` 取回。
- 摘要未展开列表/对象类输出（如 `PrivateIps`、`PublicIps`）的内部结构，引用子字段前先查询官方 schema 确认完整属性路径。

## DATASOURCE::ENS::Instance（查询实例）

### 输入属性（Properties）

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| InstanceId | string | 是 | 待查询实例的 ID。 |
| RefreshOptions | string | 否 | 栈更新时数据源的刷新策略；AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新该数据源。摘要描述截断，`Always` 的完整行为与默认值以官方 schema 为准。 |

### 可引用输出（Fn::GetAtt 属性）

DataDisk、EnsRegionId、HostName、ImageId、InstanceId、InstanceName、InstanceType、InternetMaxBandwidthOut、NetworkId、PaymentType、PrivateIpAddress、SecurityId、SystemDisk、VSwitchId。

- `DataDisk`、`SystemDisk` 为复合输出，摘要未给出子字段路径；不得凭字段名或 API/SDK 参数推断 ROS 层级，引用前查询目标官方 schema 确认完整路径，区分 `Properties`、配置对象与列表项。
- 本清单不含 `Status`、`PublicIps`、`PrivateIps`、`Period`、`Quantity` 等；不要按 `ALIYUN::ENS::Instance` 的输出清单或 API/SDK 返回字段推断数据源输出。

## ALIYUN::ENS::NetworkAclAssociation（关联网络 ACL）

把 `NetworkAclId` 指定的已有 ENS 网络 ACL 关联到 `NetworkIds` 列出的一组 ENS 网络，属于网络侧的绑定关系资源：只建立关联，不创建实例，也不创建网络 ACL 或网络本身。适用于调用方已持有网络 ACL 与网络 ID、仅需建立绑定的场景。字段约束依据离线提供的官方 ROS 资源目录与 GetResourceType 属性摘要核对，官方出处见本节末与「官方来源」；本节约束仅适用于该资源类型，不得推广到实例、数据源或其他产品资源。

### 输入属性（Properties）

两个属性均必填，须显式写在 `Properties` 下；括号内为对应 ROS 参数类型建议。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| NetworkAclId | string（String） | 是 | 待关联的网络 ACL 的 ID。 |
| NetworkIds | list（Json） | 是 | 要关联该网络 ACL 的 ENS 网络 ID 列表；官方长度约束 `Length`：`Min: 1`、`Max: 30`，即一次关联 1–30 个网络，空数组不合法。完整路径为 `Properties.NetworkIds`，列表项为网络 ID 字符串；整体传入时用 `Json` 参数 `Ref`（见下例），也可写 JSON 数组字面量，不要逐项拆开、拼接成逗号分隔字符串或传单个字符串。摘要未展开元素级 schema，元素取值格式、是否允许重复等以目标官方 schema 为准。 |

- 参数类型映射：`NetworkAclId` 由 `String` 参数传入；`NetworkIds` 由 `Json` 参数整体传入数组。`NoEcho`、`AssociationProperty` 等是 `Parameters` 下对应参数定义内的元数据，只在用户明确指定时按指定字段和值填写，不是资源属性。
- 本类型摘要未列出其他属性；其他部署模式的条件必选项未被离线摘要覆盖，依据对应资源定义核对，需要时查询目标官方 schema，不得凭字段名或 API/SDK 参数推断 ROS 层级。

### 依赖与引用

- 依赖对象是已存在的网络 ACL 与 ENS 网络。使用模板外已有资源时，ID 由已声明参数或字面量提供；同栈创建网络侧资源时，先查官方资源目录确认其资源类型与输出清单，再用 `Ref` 已声明资源或 `Fn::GetAtt` 取其合法输出建立依赖。离线摘要未包含 ENS 网络侧的创建类型，不得臆造类型名。
- `Ref` 本资源的返回值未被离线摘要覆盖；需要把该返回值当作值使用时先查目标官方 schema，不得假定它返回 `NetworkAclId`。

### 可引用输出（Fn::GetAtt 属性）

NetworkAclId。

- 唯一可用输出是 `NetworkAclId`；`NetworkIds` 只是输入属性，不在输出清单内，不能用 `Fn::GetAtt` 取回绑定列表，也不要按 `ALIYUN::ENS::Instance` 或数据源的输出清单推断本类型输出。

### 条件控制与输出引用（最小片段）

需要按开关或环境取值条件化创建时，在 `Conditions` 中用 `Fn::Equals` 比较参数引用与字面值（第一个操作数为 `{"Ref": "<参数名>"}`，第二个为对应取值），并在资源对象上声明同名 `Condition`（与 `Type`、`Properties` 同级）；凡用 `Fn::GetAtt` 引用该资源输出的输出项挂同一条件，条件不成立时资源与输出一起跳过，避免输出悬空。用户要求为每个取值各声明一个条件时逐项写入，即使某个条件暂未被资源或输出引用。参数与属性引用表达式不变，无需新增资源或属性。以下是局部片段，不是完整模板；条件名、参数名、取值与逻辑 ID 均由用户指定：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<String参数>"}, "<取值>"]}
  },
  "Resources": {
    "<关联资源逻辑ID>": {
      "Type": "ALIYUN::ENS::NetworkAclAssociation",
      "Condition": "<条件名>",
      "Properties": {
        "NetworkAclId": {"Ref": "<ACL ID String参数>"},
        "NetworkIds": {"Ref": "<网络ID列表Json参数>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<关联资源逻辑ID>", "NetworkAclId"]}
    }
  }
}
```

上面的统一局部片段即构成最小的条件控制与输出引用结构：条件成立时创建关联并输出 `NetworkAclId`，不成立时资源与输出一起跳过。片段中 `<String参数>` 仅表示环境/开关选择参数；`<ACL ID String参数>` 与 `<网络ID列表Json参数>` 分别向 `NetworkAclId`、`NetworkIds` 提供输入，三者须在 `Parameters` 中按用户指定名称分别声明，不得把选择参数同时当作关联资源输入。用参数取值做环境开关时，选择参数按用户要求声明（如必填 `String` 参数；用户指定 `AllowedValues` 时，在其参数定义内按给定顺序逐字写入取值列表，完整参数语法以 ROS 官方模板语法文档为准）；每个 `Fn::Equals` 的第二操作数须与对应允许取值逐字一致。占位符按用户指定名称替换，不得借此新增未被要求的资源、属性或输出。

### 完整示例（原生 ROS JSON）

适用条件：调用方已有一个网络 ACL 与 1–30 个 ENS 网络，需建立关联；两类前置资源的 ID 均由调用方通过参数提供。输入说明：`PrimaryNetworkAclId` 为 `String` 参数，`Ref` 后赋给必填 string 属性 `NetworkAclId`；`PrimaryNetworkIds` 为 `Json` 参数，`Ref` 后整体赋给必填 list 属性 `NetworkIds`，参数值须为含 1–30 个网络 ID 的 JSON 数组。两个参数均无默认值，全部由调用方提供。`NoEcho: true` 按本例要求写在 `PrimaryNetworkIds` 的参数定义内，属于参数级元数据，其完整行为以 ROS 官方模板语法文档为准。资源 `Primary` 显式声明 `Properties`，两个属性分别 `Ref` 对应参数；输出 `PrimaryResult` 用 `{"Fn::GetAtt": ["Primary", "NetworkAclId"]}` 取已声明资源 `Primary` 的合法输出属性，`Fn::GetAtt` 的第一个元素必须是资源逻辑 ID，不能是参数名或伪参数。示例仅使用指定资源、属性与输出，不主动补齐可选默认值；本例需求未要求条件，故不含 `Conditions`，需要开关时按上面的片段追加，不得据此给其他模板强加条件。本例的逻辑 ID、参数名与输出名是这一示例的固定写法，交付业务模板时仍按「引用、命名与模板生成通用规则」逐字保留用户指定的名称，本示例名称不得替代用户命名。示例仅覆盖绑定已有 ACL 与网络的最小结构，不含 ACL/网络本体创建，也不代表库存、权限、部署或运行时健康已验证。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryNetworkAclId": {
      "Type": "String"
    },
    "PrimaryNetworkIds": {
      "Type": "Json",
      "NoEcho": true
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::ENS::NetworkAclAssociation",
      "Properties": {
        "NetworkAclId": {"Ref": "PrimaryNetworkAclId"},
        "NetworkIds": {"Ref": "PrimaryNetworkIds"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "NetworkAclId"]}
    }
  }
}
```

- 官方出处：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkaclassociation

## 易错差异

- 两类资源输出集不同：`PrivateIps`、`PublicIps`、`UserData`、`Period`、`Quantity` 等仅属于 `ALIYUN::ENS::Instance`；`NetworkId`、`SecurityId`、`InternetMaxBandwidthOut`、`DataDisk`、`SystemDisk` 仅属于 `DATASOURCE::ENS::Instance`，不得混用。
- `InternetChargeType`（实例输入属性）与 `InternetMaxBandwidthOut`（数据源输出）是不同字段；`InternetMaxBandwidthOut` 不在实例的输入或输出清单中。
- `AutoRenew` 为 string（"True"/"False"），`UniqueSuffix` 才是 boolean，类型不得写错。
- `Period` 取值为 1–9 或 12，不含 10、11；`AutoRenewPeriod` 取值为 1、2、3、6、12，两者枚举不同。
- 实例输入属性是 `PrivateIpAddress`；输出另有 `PrivateIps`、`PublicIps`，不要混淆。
- `ALIYUN::ENS::NetworkAclAssociation` 的 `NetworkAclId` 既是必填输入也是唯一输出；`NetworkIds` 只是输入属性，不要把它当作可 `Fn::GetAtt` 的输出，也不要给该类型套用 `ALIYUN::ENS::Instance` 或数据源的输出清单。
- `NetworkIds` 是 list（由 `Json` 参数整体传入），不是 String；长度受 `Min: 1`、`Max: 30` 约束，空数组或超过 30 个元素都不合法，不要改成逗号拼接字符串。网络 ID 不是实例 ID，`InstanceId` 不能充当 `NetworkIds` 的列表项；引用其他资源输出的单个网络 ID 时须放入 JSON 数组再传入。

## 引用、命名与模板生成通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。禁止固化测试题 ID 不代表可以忽略当前用户的命名要求。
- `Ref` 可以引用：已声明的资源、已声明的参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`，完整清单以 ROS 官方模板语法文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性（以该类型输出清单为准）；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，不得合并为同一组规则。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力按需启用，启用条件见上表。用户明确指定或必填的属性即使取值等于服务默认值也须显式写入。
- 修改既有模板时仅调整用户授权部分；本页资源约束只适用于本次涉及的 ENS 资源，不得据此删除既有非目标资源。
- 参数元数据（如 `AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
- 用户为参数指定的 `AllowedValues` 取值与排列顺序须逐字、依序保留，不得重排、增删或改写；条件（如 `Fn::Equals`）中比较的字面取值须与对应 `AllowedValues` 项完全一致。
- `Parameters` / `Outputs` 的完整语法（如表达“必填”的元数据字段）不在本页覆盖范围内；使用未列字段前先查 ROS 官方模板语法文档确认支持情况。
- 引用嵌套字段时写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 任务必需但未确认的字段，查询目标官方 schema（`GetResourceType` 或官方文档）；无法确认时在交付中说明，不得臆造。

## 必要校验

- 本地：模板 JSON 可解析；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；每个资源显式声明 `Properties`；资源类型、属性名与官方类型定义一致，必填属性齐全。
- 类型与取值：属性类型与参数类型匹配（Number ↔ integer、String ↔ string）；枚举、范围与长度约束满足（`Period`、`AutoRenewPeriod`、`InternetChargeType`、`IpType`、`PaymentType`、`RefreshOptions`、`Password`、`UserData`）。
- `ALIYUN::ENS::NetworkAclAssociation`：`NetworkAclId`、`NetworkIds` 均显式声明；list 属性用 `Json` 参数（`NetworkAclId` 用 `String`、`NetworkIds` 用 `Json`），`NetworkIds` 经 `Ref` 整体传入 JSON 数组且长度 1–30；`Fn::GetAtt` 仅取 `NetworkAclId`；`NoEcho` 等参数级元数据只按用户明确指定的字段与值核对。
- 引用：`Ref` 目标为已声明资源、参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其类型输出清单内。
- 条件：需要条件的资源与输出已挂 `Condition`，且条件名已在 `Conditions` 中定义。
- 回读逐项核对：用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留；仅使用已声明的资源与输出，无擅自新增的资源、输出或元数据。
- 参数 `AllowedValues`：取值与排列顺序按用户指定依序逐项核对；条件中的字面取值与对应项完全一致。
- 在线 `ValidateTemplate`（`aliyun_api` 可用时）：失败则分析错误，必要时查 schema，修复后重试；仍失败则报告阻塞点，不宣称校验通过。工具不可用时仅做本地校验并明示未做在线校验。
- 边界：本清单仅覆盖模板结构与离线校验；库存、权限、可部署性与运行时健康需另行验证。

## 官方来源

- ALIYUN::ENS::Instance：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821
- DATASOURCE::ENS::Instance：https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance
- ALIYUN::ENS::NetworkAclAssociation：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkaclassociation
- 字段摘要来自离线提供的官方 ROS 资源目录与 GetResourceType 属性摘要；未覆盖字段、截断描述与版本差异以目标官方 schema 为准。