# 阿里云 E-MapReduce（EMR）ROS 资源参考

本页面向 EMR 原生 ROS JSON 模板（`ROSTemplateFormatVersion` 为 `2015-09-01`）的编写与修改，覆盖 `ALIYUN::EMR::Cluster`（创建集群）与 `DATASOURCE::EMR::Cluster2`（查询已有集群）：资源关系、必填与条件必填约束、可引用输出、易错差异和最小使用场景。字段与约束依据随任务提供的离线官方摘要（ROS 资源目录与 `GetResourceType` 属性摘要）核对，来源 URL 见文末。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。摘要未覆盖、截断的字段与版本差异，使用前应查询目标官方 schema（ROS `GetResourceType`，`ResourceType` 取对应资源类型）或官方文档确认；不得凭字段名或 API/SDK 参数推断 ROS 层级。本页仅记录可复用产品知识，不固化任何具体场景的逻辑 ID、参数名或完整模板答案。

Wiki 读取路径：`knowledge://clouds/aliyun/products/emr/emr.md`。

## 导航

- ROS 模板结构与最佳实践：`knowledge://clouds/aliyun/products/ros/ros-template.md`
- 参数规范（NoEcho、AssociationProperty、库存参数不设默认值）：`knowledge://clouds/aliyun/products/ros/template-parameters.md`
- 创建集群约束：见下文「ALIYUN::EMR::Cluster（创建集群）」；查询已有集群：见「DATASOURCE::EMR::Cluster2（查询集群）」。
- 命名与引用规则：见「通用命名与引用规则」；示例：见「最小使用场景（结构示例）」；校验：见「必要校验（离线）」。

## 资源关系与选型

- `ALIYUN::EMR::Cluster`：创建并管理 EMR 集群，创建成功后可通过 `Fn::GetAtt` 获取 `ClusterId` 等输出，供后续资源引用。
- `DATASOURCE::EMR::Cluster2`：只读数据源，按名称、ID、状态、类型、付费方式、资源组或标签等条件查询已存在的集群，不创建或修改资源；`Properties` 全部为可选过滤条件。
- 选型：需要新建集群时用 `ALIYUN::EMR::Cluster`；仅需按条件检索已有集群并取其 ID/详情时用 `DATASOURCE::EMR::Cluster2`。两者属性集合不同，不可混用字段。
- 典型关系：先由 `ALIYUN::EMR::Cluster` 创建集群，再用 `DATASOURCE::EMR::Cluster2` 按 `ClusterName`、`ClusterIds` 等过滤查询；数据源的 `ClusterIds` 过滤列表可接收集群资源的 `ClusterId` 输出（`Fn::GetAtt`），形成隐式依赖，查询在创建之后；GATEWAY 集群通过 `RelatedClusterId` 关联主集群。

## ALIYUN::EMR::Cluster（创建集群）

属性均位于 `Properties` 下（如 `Properties.ChargeType`）。

### 必填属性（共 8 个）

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `ChargeType` | string | 计费方式。规范取值 `PostPaid`（按量付费）、`PrePaid`（包年包月）；schema `AllowedValues` 另接受别名：`["PayAsYouGo", "PostPaid", "PayOnDemand", "Postpaid", "PostPay", "Postpay", "POSTPAY", "POST", "Subscription", "PrePaid", "Prepaid", "PrePay", "Prepay", "PREPAY", "PRE"]`。无用户指定时用规范值。 |
| `ClusterType` | string | 集群类型。文档列举 `HADOOP`、`KAFKA`、`DRUID`、`ZOOKEEPER`、`DATA_SCIENCE`、`GATEWAY` 等，非穷尽枚举；schema 未设 `AllowedValues`，其他取值以官方 schema 为准。 |
| `EmrVer` | string | EMR 版本。离线摘要未提供可用版本列表；按用户指定填写，未指定时查询官方文档或元数据确认。 |
| `HostGroup` | list | 节点组配置，必填列表。列表项字段与完整属性路径未在离线摘要展开，写入前必须经 `GetResourceType` 或官方文档页核对；可经 `Json` 类型参数整体 `Ref` 传入。 |
| `Name` | string | 集群名称，1–64 个字符；摘要确认可含中文、字母、数字、连字符（`-`），其余允许字符因摘要截断未确认，以官方文档为准。 |
| `NetType` | string | 网络类型。完整枚举未在离线摘要列出；已确认 `NetType=vpc` 时 `VpcId`、`VSwitchId` 必填。 |
| `UseLocalMetaDb` | boolean | 是否使用本地 Hive 元数据库。 |
| `ZoneId` | string | 可用区 ID。 |

### 条件必填与联动规则

- `ChargeType=PrePaid`（包年包月）→ `Period` 必填：integer，单位月，`AllowedValues: [1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 24, 36]`；`AutoRenew`（boolean）用于包年包月集群的自动续费。
- `NetType=vpc` → `VpcId`、`VSwitchId` 必填（均 string；二者在 schema 中标注可选，但此条件下必须提供）。
- `ClusterType=GATEWAY` → 通过 `RelatedClusterId`（string）指定主集群 ID。
- `HighAvailabilityEnable=true` → 高可用集群，需要两个 master 节点，`HostGroup` 配置须满足。
- `MetaStoreType`（string）取值 `local`（本地集群）、`unified`（统一元数据）、`user_rds`（用户 RDS）；取 `user_rds` 时 `MetaStoreConf`（string）应为包含 `dbUrl`、`dbUser` 等键的 JSON 字符串（`dbUrl` 形如 `jdbc:mysql://…`；摘要截断，完整键集以官方文档为准）。
- 安全组：指定已有安全组用 `SecurityGroupId`；未指定 ID 时按 `SecurityGroupName` 新建安全组（均 string）；使用已有安全组时有附加注意事项（摘要截断，见官方文档）。

### 常用可选能力（按需启用，不主动补齐）

- `MasterPwd`（string）：master 节点 SSH 密码，长度 8–30（`Length: {Min: 8, Max: 30}`）；其余复杂度要求摘要截断，以官方文档为准；敏感值参数化时按参数规范设 `NoEcho: true`。
- `IsOpenPublicIp=true`：分配公网 IP，摘要称默认设置 8 MB 带宽（单位以官方文档为准）。
- `IoOptimized`（boolean）：I/O 优化，官方默认 `true`。
- `Tags`（list）：最多 20 项（`Length: {Max: 20}`）；每项含 `Key`（必填）、`Value`；完整路径 `Properties.Tags[*].Key` / `Properties.Tags[*].Value`。
- `SshEnable`（boolean）、`KeyPairName`（string）：SSH 访问与密钥对。
- `LogPath`（string）：OSS 日志路径；`EasEnable`（boolean）：是否为高安全集群。
- `InitCustomHiveMetaDB`、`UseCustomHiveMetaDB`（boolean）：保留参数（reserved），非必填。
- 其余可选属性：`AuthorizeContent`（string）、`BootstrapAction`（list）、`ClickHouseConf`（map）、`Config`（list）、`Configurations`（string）、`DepositType`（string）、`InstanceGeneration`（string）、`MachineType`（string）、`OptionSoftWareList`（list）、`ResourceGroupId`（string）、`UserDefinedEmrEcsRole`（string，分配给 EMR 用于调用 ECS 资源的角色）、`UserInfo`（list）、`WhiteListType`（string）。按需启用并满足其启用条件；列表项结构未在摘要给出，查官方 schema。

### 可引用输出（Fn::GetAtt）

官方摘要列出的可用输出：`Arn`、`ClusterId`、`HostGroups`、`MasterNodeInnerIps`、`MasterNodePubIps`。

- `ClusterId`：创建出的集群 ID（单数），可作为后续引用或数据源过滤输入。
- `HostGroups`、`MasterNodeInnerIps`、`MasterNodePubIps`、`Arn` 的元素结构/类型未在离线摘要给出；引用其子字段前查官方 schema。
- 该资源可用输出不含复数 `ClusterIds`（`ClusterIds` 列表属于 `DATASOURCE::EMR::Cluster2`）。

## DATASOURCE::EMR::Cluster2（查询集群）

### 过滤属性（全部可选，位于 Properties 下）

| 属性 | 类型 | 说明 |
| --- | --- | --- |
| `ClusterIds` | list | 按 EMR 集群 ID 列表过滤。 |
| `ClusterName` | string | 按集群名称过滤。 |
| `ClusterStates` | list | 按集群状态列表过滤；状态枚举离线摘要未给出，查官方定义。 |
| `ClusterType` | list | 按集群类型列表过滤（与 Cluster 资源的 string 型 `ClusterType` 同名不同类型）。 |
| `PaymentTypes` | list | 按付费类型过滤。 |
| `RefreshOptions` | string | 栈更新时数据源刷新策略；`AllowedValues: ["Always", "Never"]`；`Never` 表示栈更新时不刷新数据源（摘要截断）；`Always` 的完整语义与默认值未在摘要给出，以官方文档为准。 |
| `ResourceGroupId` | string | 按资源组 ID 过滤。 |
| `Tags` | list | 按标签过滤，最多 5 项（`Length: {Max: 5}`）。 |

数据源不创建资源；过滤属性按用户要求或查询需要填写，不主动补齐。

### 可引用输出（Fn::GetAtt）

- `ClusterIds`：list，查询到的 EMR 集群 ID 列表。
- `Clusters`：集群详情列表；元素字段未在离线摘要展开，引用具体子字段前查官方 schema。

### 易错差异

- 输出单复数：`ALIYUN::EMR::Cluster` 输出 `ClusterId`（单数）；`DATASOURCE::EMR::Cluster2` 输出 `ClusterIds`（list）与 `Clusters`，没有单数 `ClusterId`。不要对创建资源取 `ClusterIds`，也不要对数据源取 `ClusterId`。
- `ClusterIds` 在数据源中既是可选输入过滤属性（`Properties.ClusterIds`）又是输出属性（`Fn::GetAtt` 的 `ClusterIds`），前者是查询条件、后者是查询结果，路径与语义不同，不要混用。
- 同名属性类型不同：`ClusterType` 在 `ALIYUN::EMR::Cluster` 为 string（单值必填），在 `DATASOURCE::EMR::Cluster2` 为 list（多值可选过滤），不得混用。
- `Tags` 数量上限不同：`ALIYUN::EMR::Cluster` 最多 20 项，`DATASOURCE::EMR::Cluster2` 最多 5 项。
- 计费字段名不同：Cluster 资源用 `ChargeType`（string），数据源过滤用 `PaymentTypes`（list）。

## 通用命名与引用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名、引用表达式与参数约束（如 `AllowedValues` 的取值及顺序）同理逐字保留；用户指定的命名及未授权改动的部分必须原样保留。本页示例中的占位符不是命名建议。
- 引用目标（两类运算分别核对，不得合并为同一组合法目标）：
  - `Ref`：可引用已声明资源、已声明参数或支持的 ROS 伪参数。
  - `Fn::GetAtt`：只能获取已声明资源的合法属性（属性名以上文各资源输出列表为准），形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；不能把参数或伪参数作为被取属性的资源。取数据源结果（如 `ClusterIds`、`Clusters`）用 `Fn::GetAtt` 指向该数据源资源；取参数值或资源标识用 `Ref`。
- 属性填写范围：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（即使官方文档给出默认值）；用户明确指定的资源模式、版本、规格或配套云服务选择须落实到对应 ROS 属性，即使等于服务默认值也显式写入；参数定义同理，不主动添加 `Default`、`AllowedValues` 或元数据，未设默认值的必填参数由调用方提供；输出定义只写用户指定的字段（如 `Value`、`Condition`），不主动添加未要求的输出元数据（如 `Label`、`Description`）；其他 Wiki 页的通用输出风格建议（如为所有输出定义 `Label`）不构成产品必填约束，仅在用户未限定输出字段时适用，用户明确指定输出内容或要求仅使用指定字段时以用户指定为准；常用可选能力按需启用并满足其启用条件。
- 约束适用范围：本页资源类型约束仅适用于本次涉及的资源，不据此删除模板中既有的非目标资源。
- 属性层级：区分 `Properties`、配置对象与列表项；常用嵌套字段写明所属资源与完整属性路径（如 `Properties.Tags[*].Key`），不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 未确认字段：任务必需但本页/离线摘要未确认的字段（如 `HostGroup` 列表项、`NetType` 完整枚举、`EmrVer` 取值、`ClusterStates` 枚举、`Clusters` 元素字段），先查询目标官方 schema（ROS `GetResourceType` 或官方文档页）；无法确认时在交付说明中注明，不得臆造层级或取值。
- 参数元数据：`AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内；通用参数规范（NoEcho、Label、分组等）见参数规范页。用户明确指定参数元数据时，只按用户指定的字段和值填写，不添加未要求的元数据。库存相关参数（如 `ZoneId`）不设 `Default` 与 `AllowedValues`，部署前经可用性查询确定；是否设 `NoEcho: true` 由用户要求与参数规范决定，不是 EMR 产品约束。
- 条件资源：资源与输出可通过 `Condition` 绑定 `Conditions` 中定义的条件；常用字符串模式参数配合 `Fn::Equals`，第一操作数 `Ref` 该参数、第二操作数为对应环境值（如 `{"Fn::Equals": [{"Ref": "<模式参数>"}, "<环境值>"]}`），资源与输出挂接同一条件。条件名、参数名与取值以用户指定为准。用户明确指定的条件（含按模式/环境枚举逐一生成的条件）应全部定义并保留，即使某条件当前未被资源或输出引用，也不得自行删减或合并。

## 最小使用场景（结构示例）

以下仅为最短局部结构示例，占位符以用户实际指定为准，不是完整模板，也不是命名建议。场景：参数化创建一个集群 → 数据源经 `ClusterIds` 过滤列表接收新建集群 ID 并查询（隐式依赖）→ 输出集群 ID 与数据源查询结果。

创建集群并查询（仅列必填属性，各属性经 `Ref` 参数化；`HostGroup` 可经 `Json` 类型参数整体传入，列表项结构查官方 schema；数据源也可改按 `ClusterName` 等过滤已有集群，此时不依赖新建资源）：

```json
{
  "Resources": {
    "<集群逻辑ID>": {
      "Type": "ALIYUN::EMR::Cluster",
      "Properties": {
        "ChargeType": {"Ref": "<ChargeType参数名>"},
        "ClusterType": {"Ref": "<ClusterType参数名>"},
        "EmrVer": {"Ref": "<EmrVer参数名>"},
        "HostGroup": {"Ref": "<HostGroup参数名>"},
        "Name": {"Ref": "<Name参数名>"},
        "NetType": {"Ref": "<NetType参数名>"},
        "UseLocalMetaDb": {"Ref": "<UseLocalMetaDb参数名>"},
        "ZoneId": {"Ref": "<ZoneId参数名>"}
      }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::EMR::Cluster2",
      "Properties": {
        "ClusterIds": [{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}]
      }
    }
  }
}
```

输出片段（尖括号内的逻辑 ID 和输出名须替换为用户指定的名称；如需条件启用，在资源与输出上挂接同一 `Condition`）：

```json
{
  "Outputs": {
    "<输出名A>": {"Value": {"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}},
    "<输出名B>": {"Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "ClusterIds"]}}
  }
}
```

## 工具查询顺序与重试

- 查询顺序：本页与离线官方摘要 → ROS 资源类型定义（ROS `GetResourceType` 或官方资源文档）→ `Emr/CreateCluster` API 元数据（补充业务含义）→ 官方文档搜索。ROS 属性层级以资源类型定义为准，不得凭 API/SDK 参数推断。
- 元数据或文档搜索返回临时不可用（如元数据暂不可用、DNS 解析失败）时，按工具提示短暂等待后重试同一调用一次；仍失败则如实报告临时故障，改用已有离线官方知识核对，并在交付说明中注明未能在线校验；不得把 API 当作不受支持，也不得编造字段。

## 必要校验（离线）

1. `template.json` 可解析为 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. Cluster 资源 8 个必填属性齐全，位于 `Resources.<逻辑ID>.Properties` 下，类型匹配（如 `UseLocalMetaDb` 为 boolean，`HostGroup` 为 list、可经 `Json` 参数传入）。
3. 枚举与范围：`ChargeType`、`Period`、`RefreshOptions` 的 `AllowedValues`；`Name` 1–64；`MasterPwd` 8–30；`Tags` 上限按资源区分（Cluster 20 / Cluster2 5）。
4. 条件必填成对出现：`PrePaid`→`Period`；`vpc`→`VpcId`+`VSwitchId`；`GATEWAY`→`RelatedClusterId`；`user_rds`→`MetaStoreConf`；`HighAvailabilityEnable=true`→双 master 配置。
5. 引用逐项核对：`Ref` 目标为已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 目标为已声明资源且属性名属于该资源可用输出列表；属性层级正确。
6. 用户指定的逻辑 ID、参数名、引用表达式、参数约束（含 `AllowedValues` 取值与顺序）、条件与参数元数据逐字保留、逐项核对；用户明确指定的资源模式、版本、规格或配套云服务选择已落实到对应 ROS 属性（即使等于服务默认值也显式写入）；即使知识库示例使用另一种有效写法，也按用户约束输出。
7. 回读交付文件，确认无遗漏、无多余资源、输出或未要求的元数据。
8. 离线校验仅覆盖模板结构与字段约束，不证明库存、权限、部署或运行时健康；未确认字段须标注并说明查询目标。

## 官方来源

- `ALIYUN::EMR::Cluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster#concept-xsc-jmm-4fb
- `DATASOURCE::EMR::Cluster2`：https://help.aliyun.com/zh/ros/developer-reference/paidlc-2
- 字段、必填性与约束依据随任务提供的离线官方摘要（ROS 资源目录与 `GetResourceType` 属性摘要）；URL 记录出处，离线环境不访问网络。