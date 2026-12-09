# 云原生数据库 PolarDB

PolarDB 是阿里云的云原生关系型数据库服务，常用引擎为 MySQL。在 ROS（资源编排服务）中以集群为组织单位：数据库、账号与授权、连接端点、连接地址和访问白名单都归属于某个集群，通过集群 ID（`DBClusterId`）关联。本页覆盖 `ALIYUN::POLARDB::DBCluster`、`DBNodes`、`Database`、`Account`、`AccountPrivilege`、`DBClusterEndpoint`、`DBClusterEndpointAddress`、`DBClusterAccessWhiteList` 八个核心资源，面向模板生成与离线校验。引擎与版本组合、节点规格售卖、可用区库存、交换机归属、网络连通性、账号权限生效与部署结果由部署方在云端核对，本页不代表这些已验证。

除上述八个核心资源外，本页还覆盖 `ALIYUN::POLARDB::AITask`（AI 任务）：为既有集群开通 PolarDB for AI 功能，依赖已存在的集群、数据库账号和匹配的 AI 节点，字段约束、依赖引用与完整示例见「ALIYUN::POLARDB::AITask（AI 任务）」小节。

此外，本页还覆盖数据源类型 `DATASOURCE::POLARDB::DBClusters`：按筛选条件查询环境中**已存在**的 PolarDB 集群列表（不创建、不修改集群），查询输出可供其他资源或输出引用；使用前提（集群已存在）、筛选属性、输出的模板引用方式与完整示例见「DATASOURCE::POLARDB::DBClusters（查询已有集群列表）」小节。

典型编排场景：新建或复用集群 → 创建数据库与账号并授权 → 配置集群连接端点（仅需公网时再管理连接地址）→ 收紧访问白名单；模板应输出集群与端点的标识类属性，供后续资源或运维引用。

## 资源清单与依赖关系

按需求先在下表定位资源，再读对应资源小节核对必填性、枚举、可更新性与返回属性；引用写法、字段核对顺序与失败处理见「通用模板与引用规则」。表中“选用条件”是按需声明的取舍，不是产品能力限制。

| 资源类型 | 用途 | 选用条件（何时声明 / 何时不声明） | 依赖 / 引用关系 |
| --- | --- | --- | --- |
| `ALIYUN::POLARDB::DBCluster` | 新建并管理 PolarDB 集群（引擎、版本、规格、网络、白名单） | 仅新建集群时声明；复用已有集群时不声明，集群 ID 由参数传入 | `VpcId`、`VSwitchId` 指定集群网络（Schema 标记可选、不可更新）；复用已有网络时引用同一 VPC 中的输入 |
| `ALIYUN::POLARDB::Database` | 在集群内建库，可附带账号授权 | 需要新建数据库时声明；库已存在、只需授权时改用 `AccountPrivilege` | 依赖 `DBCluster`（`DBClusterId`）；内嵌授权时引用账号名 |
| `ALIYUN::POLARDB::Account` | 在集群内创建数据库账号 | 需要新账号时声明；账号已存在时不重复创建，只做授权 | 依赖 `DBCluster`（`DBClusterId`） |
| `ALIYUN::POLARDB::AccountPrivilege` | 独立声明账号对数据库的授权 | 账号与库已存在（或由同栈资源创建）且需独立管理授权时声明；与 `Database` 内嵌授权二选一 | 引用所属集群、账号与数据库 |
| `ALIYUN::POLARDB::DBClusterEndpoint` | 创建自定义集群访问端点 | 需要独立流量入口（如只读入口）时声明；默认集群地址已满足需求时不新增 | 依赖 `DBCluster`（`DBClusterId`） |
| `ALIYUN::POLARDB::DBClusterEndpointAddress` | 申请/管理端点公网地址、变更已有私网地址 | 仅显式需要公网地址或变更已有私网地址时声明；只需内网访问时不声明（省略 `NetType` 即为 `Public`） | 引用所属集群与目标端点（`DBEndpointId`） |
| `ALIYUN::POLARDB::DBClusterAccessWhiteList` | 独立管理集群访问 IP 白名单 | 需要独立管理白名单分组，或需要在集群创建后调整白名单时声明；仅在建集群时一次性设置可用 `DBCluster.SecurityIPList`（创建后不可更新），同一白名单分组只在一处管理 | 依赖 `DBCluster` |
| `ALIYUN::POLARDB::DBNodes` | 为集群新增/管理节点 | 仅用户明确要求显式新增或管理节点时声明；新建集群的节点规格由 `DBCluster.DBNodeClass` 描述 | 依赖 `DBCluster` |
| `ALIYUN::POLARDB::AITask` | 为既有集群开通 PolarDB for AI 功能（AI 任务） | 仅用户明确要求开通 AI 功能时声明；不用于新建集群、数据库或账号，集群和数据库账号须已存在或由同栈创建。需要的 AI 节点须在开通前就绪 | 依赖 `DBCluster`（`DBClusterId` 由参数传入，或同栈集群经 `Fn::GetAtt` 引用）；账号名与口令由参数传入，口令用 `NoEcho` 遮蔽 |
| `DATASOURCE::POLARDB::DBClusters` | 按筛选条件查询已有 PolarDB 集群列表（数据源，只读，不创建集群） | 仅需要查询环境中既有集群并把结果供其他资源或输出引用时声明；新建集群仍用 `DBCluster`，同栈新建时直接引用其返回属性即可；已知单个集群 ID 时直接由参数传入，无需声明数据源 | 前提是目标集群已存在；筛选属性均为可选；输出 `DbClusterIds`、`DBClusters` 为列表，供其他资源经 `Fn::GetAtt` 引用 |

- 依赖优先通过属性引用（`Ref` / `Fn::GetAtt`）表达，ROS 据此推导创建顺序；没有直接属性引用但有时序要求时用 `DependsOn` 显式声明（典型：建库授权与建账号共用同一用户名参数）。
- 新建集群：声明 `DBCluster`，其余资源引用它形成隐式依赖。复用已有集群：不声明 `DBCluster`，把已有集群 ID 作为参数传给各资源的 `DBClusterId`，其余写法不变；不要在模板中重复声明集群。
- 资源类型名逐字使用官方清单：端点资源是 `ALIYUN::POLARDB::DBClusterEndpoint`；不要凭 API 术语（如 `DBEndpointId`）或记忆臆造类型名（如 `ALIYUN::POLARDB::DBEndpoint`，该拼写不在本页覆盖的官方资源清单中）。

## 通用模板与引用规则

- 模板使用 `ROSTemplateFormatVersion: "2015-09-01"`；资源写在 `Resources` 下，参数写在 `Parameters` 下，输出写在 `Outputs` 下。
- **用户明确指定的资源逻辑 ID 必须逐字保留**：`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名与其他未授权改动的内容同样保留；修改既有模板时只改动用户要求的资源与属性，保留其余已声明资源（包括非 PolarDB 资源）。
- `Ref` 可以引用已声明的资源、已声明的参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取**已声明资源**的合法属性，不能把参数或伪参数当作被取属性的资源，也不能获取资源未定义的属性。两者合法目标不同，分别核对，不可混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性的默认值；用户显式要求的取值即使与服务默认一致也要显式写入。常用可选能力按下文各资源说明的启用条件按需使用。
- 字段核对顺序（逐级下降，命中即停）：① 本页（`knowledge://clouds/aliyun/products/polardb/polardb.md`）的资源清单与对应资源小节；② 该资源类型的官方 ROS 资源类型文档（入口见「官方来源」）；③ ROS `GetResourceType` 元数据，或环境提供的原生 IaC 技能的 schema 查询能力。需要精确枚举、必填性、默认值、可更新性或本页未覆盖的新字段时，至少核对到 ②。不得凭字段名或 API/SDK 参数推断 ROS 属性层级；控制台/OpenAPI 术语仅辅助理解。各级都查不到或渠道不可用时，在交付中如实说明缺口，不臆测取值。
- 工具选择：模板生成与校验优先使用环境提供的原生阿里云 IaC 技能（如 `iac-aliyun`）及其模板校验能力；本地校验用 JSON/YAML 解析器检查语法，再用脚本核对 `Ref` / `Fn::GetAtt` 目标是否已声明、属性是否在该资源的返回属性列表内。校验不等于部署：未经用户明确要求不调用预览、部署或任何云端变更接口；任务限制联网时只用本页与已验证离线知识完成模板，不发起网络请求，并把未确认字段列入交付说明。
- 失败分类与重试（先分类再决定是否重试）：
  - 临时性失败（DNS 解析失败、连接超时、服务暂不可用或 5xx）：短暂等待后**原样重试同一调用一次**；仍失败则如实报告临时失败，降级到已验证的离线知识并标注未确认项。不得改写资源类型名、属性名或换用猜测的接口来绕过失败，也不得把临时失败当作“资源/接口不存在”而臆造类型或属性。
  - 确定性失败（资源类型或属性不存在、枚举非法、权限不足、参数校验不通过）：不是临时故障，不重试同一调用；回到官方 Schema 核对拼写与属性层级，或修正输入与模板。
  - 本地校验报错（JSON/YAML 语法、`Ref` 目标未声明、`Fn::GetAtt` 属性非法、必填缺失）：修模板而不是重试工具，修完重跑同一校验。
  - 同一查询最多一次原样重试，避免循环消耗；仍无法确认的字段写入交付说明，不写成已确认。
- 参数定义核对：类型、`Default`、`NoEcho`、`AssociationProperty`（及 `AssociationPropertyMetadata`）都写在 `Parameters` 下对应参数的定义内，不是资源属性；用户未要求时不补 `Default` 与关联元数据。复用已有集群、端点等资源时，其 ID 一般以 String 参数传入。口令类输入（如账号密码）用 `NoEcho: true` 的参数传入并遮蔽，不写明文，不得出现在 `Outputs` 或描述中。常见关联类型标识：VPC ID 用 `ALIYUN::ECS::VPC::VPCId`，交换机 ID 用 `ALIYUN::VPC::VSwitch::VSwitchId`，PolarDB 节点规格用 `ALIYUN::POLARDB::DBCluster::DBNodeClass`，选择已有 PolarDB 集群用 `ALIYUN::POLARDB::DBCluster::DBClusterId`；关联元数据仅在用户明确要求时按其指定的字段和值填写。

## ALIYUN::POLARDB::DBCluster（集群）

新建 PolarDB 集群，是 `Database`、`Account`、`DBClusterEndpoint` 等资源的依赖根。官方 ROS Schema 中 `DBType`、`DBVersion`、`DBNodeClass`、`PayType` 均为必填。前 3 项不可更新，`PayType` 标记为可更新。`VpcId`、`VSwitchId` 在 Schema 中标记为可选（Required=No）、同样不可更新，集群网络类型 `ClusterNetworkType`（String，Schema 标记可选、不可更新）取值为 `VPC`。新建集群时仍应按业务网络要求显式指定 `VpcId`/`VSwitchId`，“Schema 可选”不等于可以省略网络规划；复用已有网络时引用同一 VPC 中的输入。

- `DBType`：数据库引擎，允许值 `MySQL`、`PostgreSQL`、`Oracle`（常用 `MySQL`）；`DBVersion`：引擎版本，必须与 `DBType` 匹配。官方页列出的对应关系如 `MySQL`→`5.6`/`8.0`、`PostgreSQL`→`11`、`Oracle`→`11`；完整允许值与地域可用性以官方 Schema 和产品文档为准，本页不固定取值组合；部署前由部署方核对目标地域的引擎支持与可用区库存。
- `DBNodeClass`：节点规格，通常引用规格参数而非写死取值；可用规格按地域/可用区以官方售卖文档为准。
- `PayType`：付费方式，允许值 `Postpaid`（按量付费）、`Prepaid`（订阅/包年包月）；默认行为以官方 Schema 为准。
- `VpcId`、`VSwitchId`（String，Schema 标记可选，不可更新）：集群所在 VPC 与交换机；复用已有 VPC 与交换机时引用同一网络中的输入，交换机必须归属所选 VPC。未经用户要求不修改既有网络。
- `SecurityIPList`（String，可选，不可更新）：集群 IP 白名单，应限制为实际需要访问的客户端网段，不要放开为任意来源。该属性创建后不可更新；如需在创建后调整白名单，改用 `ALIYUN::POLARDB::DBClusterAccessWhiteList`（其 `SecurityIps` 可更新）管理，同一白名单分组由一个资源管理。
- `DBClusterDescription`（String，可选，可更新）：集群描述，长度 2–256 个字符，可包含英文字母、汉字、数字、半角逗号（`,`）与连字符（`-`），须以英文字母或汉字开头，不能以 `http://` 或 `https://` 开头；仅在用户要求时填写。

可引用的返回属性（用于 `Fn::GetAtt` 或 `Outputs`）：`DBClusterId`（集群 ID）、`PrimaryConnectionString`（主连接地址）、`ClusterConnectionString`（集群连接地址）、`ClusterEndpointId`（集群端点标识）、`PrimaryEndpointId`（主端点标识）、`DBNodeIds`（集群节点 ID 列表）、`OrderId`（订单 ID）。主地址与集群地址是不同连接串，按用途区分后选择输出，不要混用；集群的订单属性是单数 `OrderId`，不要与 `DBNodes` 返回的 `OrderIds`（订单 ID 列表）混写。完整返回属性列表见官方文档。最短引用示例（占位符，逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<集群资源逻辑ID>", "DBClusterId"] }
```

## ALIYUN::POLARDB::Database（数据库）

在集群内创建数据库。必填属性：`DBClusterId`、`DBName`、`CharacterSetName`；字符集取值需与引擎版本匹配，按官方 Schema 核对。

可选地在建库的同时授权：指定 `AccountName` 与 `AccountPrivilege`（权限区分 `ReadOnly`、`ReadWrite` 等，完整枚举见官方 Schema），为已有或同栈的**普通账号**授权。当建库授权与 `Account` 资源使用同一用户名参数时，二者没有直接属性引用，应给 `Database` 加 `DependsOn` 指向账号资源，使授权等待账号创建完成：

```yaml
<用户指定的数据库逻辑ID>:
  Type: ALIYUN::POLARDB::Database
  DependsOn: <用户指定的账号逻辑ID>
  Properties:
    DBClusterId: {Ref: <集群ID参数名>}   # 同栈集群改用 Fn::GetAtt 取 DBClusterId
    # 其余属性按需求与官方 Schema 填写
```

`Database` 没有可用于 `Fn::GetAtt` 的返回属性；需要输出库名时引用对应输入参数或用户给定值，不要对该资源写 `Fn::GetAtt`。

## ALIYUN::POLARDB::Account（账号）

由 `DBClusterId`、`AccountName`、`AccountPassword` 在集群内创建数据库账号。`AccountType` 按权限要求选择：普通账号用 `Normal`；该属性默认值为 `Super`（高权限账号），因此需要普通账号或库级最小权限授权时必须显式写 `AccountType: Normal`，不能依赖默认值。账号命名等约束以官方 Schema 为准。口令通过 `NoEcho: true` 参数传入并遮蔽，避免在任何输出中回显。该资源没有可用于 `Fn::GetAtt` 的返回属性；需要输出账号名时引用对应输入参数。

## ALIYUN::POLARDB::AccountPrivilege（独立授权）

以独立资源把某账号对某数据库的权限单独声明和管理。四个属性均为 String、必填且不可更新：`DBClusterId`（所属集群）、`AccountName`（账号名）、`DBName`（目标数据库名）、`AccountPrivilege`（权限，允许值 `ReadWrite`、`ReadOnly`、`DMLOnly`、`DDLOnly`）。`DBName` 可用英文逗号分隔多个库名一次授权多库；此时 `AccountPrivilege` 中的权限个数必须与库名个数一致，并按顺序一一对应。

引用关系：`DBClusterId` 对同栈集群用 `Fn::GetAtt` 取 `DBCluster` 的 `DBClusterId`，已有集群由集群 ID 参数传入；`AccountName`、`DBName` 是名称字符串，而 `Account`、`Database` 没有返回属性，因此填写创建它们时使用的同一参数或用户给定名称，不能对这两个资源写 `Fn::GetAtt`。

账号与库必须先存在；账号名/库名经参数传递时不会形成对同栈 `Account`/`Database` 资源的隐式依赖，须用 `DependsOn` 显式排序。它与 `Database` 内嵌的 `AccountName`/`AccountPrivilege` 授权是两种可选写法，同一账号—数据库组合的授权只在一处表达，避免重复或相互覆盖。官方文档未列出该资源可引用的 `Fn::GetAtt` 返回属性；需要输出账号名或库名时引用对应输入参数，不要臆造返回属性。

## ALIYUN::POLARDB::DBClusterEndpoint（自定义集群端点）

为集群创建自定义访问端点（例如只读流量入口）。`DBClusterId` 必填：同栈集群用 `Fn::GetAtt` 取集群的 `DBClusterId`，已有集群由集群 ID 参数传入，不必新建集群。常用属性：

- `EndpointType`：创建自定义端点用 `Custom`；完整允许值以官方 Schema 为准。
- `ReadWriteMode`：读写模式，只读端点用 `ReadOnly`；完整枚举与默认值以官方 Schema 为准。
- `AutoAddNewNodes`：新增节点是否自动加入端点，`Enable` 表示自动纳入；完整枚举与默认值以官方 Schema 为准。
- `Nodes`（List，可选）：处理该端点读请求的节点列表（节点 ID 字符串数组）。指定时至少给出两个节点；不指定时集群内全部节点都处理发往该端点的读请求。仅在用户明确要求限定节点时填写。

返回属性区分两类标识：`DBEndpointId` 是端点标识，供 `DBClusterEndpointAddress` 等资源引用；`ConnectionString` 是连接地址，供客户端连接或输出展示。二者不可混用，模板宜按用途输出。只需内网访问时，声明本资源即可获得内网连接地址，不声明 `DBClusterEndpointAddress`、不分配公网地址。注意：`NetType` 是地址资源（`DBClusterEndpointAddress`）的属性，不要凭 API 术语加到端点资源上；未经用户要求不修改既有网络与白名单。

## ALIYUN::POLARDB::DBClusterEndpointAddress（端点连接地址）

用于显式申请或管理端点的连接地址。`DBClusterId` 与 `DBEndpointId` 均为 String、必填且不可更新：集群 ID 对同栈集群用 `Fn::GetAtt` 取 `DBClusterId`、已有集群由参数传入；`DBEndpointId` 引用目标端点，同栈端点用 `Fn::GetAtt` 取端点资源的 `DBEndpointId`，已有端点由参数传入端点标识。

- `NetType`（String，可选，不可更新）：网络类型，允许值 `Public`、`Private`，官方默认值为 `Public`。因此声明本资源而不显式指定 `NetType` 就是申请公网地址；只需内网访问时不要声明本资源。
- `NetType=Public`：申请公网地址，可用 `ConnectionStringPrefix` 自定义地址前缀。
- `NetType=Private`：用于变更**已有私网地址**，不能当成创建公网连接的写法。
- `ConnectionStringPrefix`（String，可选，可更新）：地址前缀，只能包含小写字母、数字和连字符（`-`），必须以字母开头、不能以连字符结尾；长度 6–30 个字符。

可引用返回属性：`ConnectionString`（连接地址）、`Address`（IP 地址）。外网地址本身不授予数据库访问权限，连接仍受账号授权、IP 白名单和网络策略约束。

## ALIYUN::POLARDB::DBClusterAccessWhiteList 与 DBNodes

- `ALIYUN::POLARDB::DBClusterAccessWhiteList`：以独立资源管理集群访问 IP 白名单，依赖 `DBCluster`。属性：`DBClusterId`（String，必填）；`SecurityIps`（String，必填，可更新）为白名单列表，英文逗号分隔，支持单个 IP 与 CIDR 网段（前缀位数 1–32），每个白名单分组最多 1000 个条目；`DBClusterIPArrayName`（String，可选）为白名单分组名，产品默认值 `Default`，每个集群最多 50 个分组。可引用返回属性 `DBClusterId`。分组名属可选属性，按通用规则不主动补齐默认值，仅在用户要求指定分组时填写。白名单应限制为实际应用网段。它与 `DBCluster.SecurityIPList` 是集群属性内置白名单与独立白名单资源两种管理途径：`DBCluster.SecurityIPList` 创建后不可更新，本资源的 `SecurityIps` 可更新，创建后的白名单调整应使用本资源。同一白名单分组由一个资源管理，避免相互覆盖。
- `ALIYUN::POLARDB::DBNodes`：为指定集群新增节点，依赖 `DBCluster`。必填属性：`DBClusterId`（String）、`Amount`（Integer，新增节点个数，可更新）。可选属性：`ImciSwitch`（是否开启列存索引 IMCI）、`DBNodeType`（节点类型）、`ResourceGroupId`（资源组）；`ImciSwitch` 可取 `ON` 或 `OFF`，`DBNodeType` 可取 `RO`、`STANDBY` 或 `DLNode`。可引用返回属性：`DBNodeIds`（新增节点 ID 列表）、`OrderIds`（新增节点的订单 ID 列表）。新建集群的节点规格已由 `DBCluster.DBNodeClass` 描述；仅在用户明确要求显式管理节点时才声明该资源，不默认追加。可通过 `EndpointBindList` 指定新增节点要加入的端点。省略该属性时，新增节点加入 `AutoAddNewNodes` 为 `Enable` 的端点。

## ALIYUN::POLARDB::AITask（AI 任务）

在已有 PolarDB 集群上开通 PolarDB for AI 功能（创建 AI 任务）。该资源不创建集群，也不用于新建数据库或账号（账号创建与授权见 `Account`、`AccountPrivilege` 小节）。最小场景是复用既有集群：不声明 `DBCluster`，已有集群 ID 由调用方以 String 参数传入 `DBClusterId`；同栈新建集群时改用 `Fn::GetAtt` 取 `DBCluster` 资源的 `DBClusterId`，由属性引用形成隐式依赖，集群资源逻辑 ID 以用户指定为准。

属性（依据官方 ROS 资源页，字段名逐字保留，来源入口见「官方来源」）：

- `DBClusterId`（String，必填）：所属集群的 ID。
- `Username`（String，必填）：用于开通 PolarDB for AI 功能的数据库账号，须已存在于目标集群，由调用方提供。
- `Password`（String，必填）：上述数据库账号的口令。按通用规则用 `NoEcho: true` 的 String 参数传入并遮蔽，不写明文，也不得出现在 `Outputs` 或描述中。
- `NodeType`（String，可选）：节点类型，允许值 `DLNode`（AI 节点，官方默认值）、`SearchNode`（搜索 AI 节点）。按通用规则不主动补齐该可选默认值；用户明确指定节点类型时，即使取值等于默认值 `DLNode` 也要显式写入，并优先通过参数引用而非写死取值。
- 其他部署模式的条件必填项本页未完整覆盖，使用前按「通用模板与引用规则」的核对顺序查询该资源的官方 ROS Schema 或 `GetResourceType` 元数据确认，不得凭字段名或 API/SDK 参数推断字段或取值。

可引用返回属性：`DBClusterId`（所属集群 ID）。官方页仅列出该返回属性，不要为该资源臆造其他输出；需要输出账号名或节点类型等信息时，用 `Ref` 引用对应的已声明输入参数，不得对参数或伪参数写 `Fn::GetAtt`。

适用条件与依赖排序：目标集群与数据库账号必须先存在（由同栈资源创建，或既有资源经参数传入）。[PolarDB OpenAITask 文档](https://help.aliyun.com/zh/polardb/api-polardb-2017-08-01-openaitask) 还要求目标集群已具备 AI 节点，选择 `SearchNode` 时需已有搜索类 AI 节点。账号名、口令经参数传递时不会形成对同栈 `DBCluster`/`Account` 资源的隐式依赖，同栈创建时用属性引用或 `DependsOn` 显式排序；`Account` 没有可用于 `Fn::GetAtt` 的返回属性，账号名只能引用创建它时使用的同一参数或用户给定名称，与同栈 `Account` 的先后顺序须用 `DependsOn` 表达。目标地域与引擎版本对 PolarDB for AI 的支持、AI 节点规格售卖、账号能否开通该功能以及开通结果由部署方在云端核对，本页仅覆盖模板生成与离线校验。用户明确要求按环境条件启用资源或输出时，使用 ROS 通用 `Conditions` 机制（如 `Fn::Equals` 比较参数取值与给定值），并在资源与输出上声明对应 `Condition`；条件名、比较取值与操作数顺序逐字按用户指定，仅在明确要求时添加。

完整 ROS JSON 示例（引用既有 DBCluster 创建 AI 任务的最小模板）：不声明集群资源，已有集群 ID 由调用方通过 `PrimaryDBClusterId` 传入；四个参数均为 String、均无 `Default`，全部由调用方提供；`NodeType` 虽在 Schema 中可选，仍按用户要求经参数引用显式写入；输出 `PrimaryResult` 用 `Fn::GetAtt` 取 `Primary` 资源的 `DBClusterId` 返回属性。下例的逻辑 ID `Primary`、参数名与输出名是该场景用户指定的逐字命名，仅适用于该场景；生成其他模板时以用户明确指定的命名为准，不得把示例命名当作通用约定复制：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryDBClusterId": { "Type": "String" },
    "PrimaryNodeType": { "Type": "String" },
    "PrimaryPassword": { "Type": "String", "NoEcho": true },
    "PrimaryUsername": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::POLARDB::AITask",
      "Properties": {
        "DBClusterId": { "Ref": "PrimaryDBClusterId" },
        "NodeType": { "Ref": "PrimaryNodeType" },
        "Password": { "Ref": "PrimaryPassword" },
        "Username": { "Ref": "PrimaryUsername" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "DBClusterId"] }
    }
  }
}
```

示例说明：

- 四个参数均为 String、由调用方提供、不设 `Default`：`PrimaryDBClusterId` 传入已有集群 ID；`PrimaryNodeType` 传入节点类型（`DLNode` 或 `SearchNode`）；`PrimaryUsername`、`PrimaryPassword` 传入开通 AI 功能的数据库账号与口令，口令参数以 `NoEcho: true` 遮蔽回显。
- 资源逻辑 ID `Primary` 逐字保留，`Properties` 逐项用 `Ref` 引用对应已声明参数，符合“`Ref` 可引用已声明参数”的通用规则。
- 输出 `PrimaryResult` 用 `{"Fn::GetAtt": ["Primary", "DBClusterId"]}` 获取已声明资源 `Primary` 的合法返回属性；不得对参数或伪参数写 `Fn::GetAtt`。
- 同栈新建集群时，把 `DBClusterId` 改为引用集群资源的 `DBClusterId` 返回属性。账号和 AI 节点也由同栈创建时，通过属性引用或 `DependsOn` 让 AI 任务在它们就绪后开通。

## DATASOURCE::POLARDB::DBClusters（查询已有集群列表）

数据源资源：按筛选条件查询当前环境（调用方账号与目标地域）中**已存在**的 PolarDB 集群列表，把查询结果作为返回属性供其他资源或输出引用；本资源不创建、不修改、不删除集群，新建集群仍用 `ALIYUN::POLARDB::DBCluster`。使用前提：目标集群必须已存在（栈外既有、由其他栈或手工创建）；没有集群满足筛选条件时查询结果为空列表，下游引用须考虑空结果。已知单个集群 ID 时，按通用规则直接以 String 参数传入各资源的 `DBClusterId`，无需声明本数据源；需要按版本、引擎、资源组等条件动态发现集群列表时才声明本类型。集群在同栈新建时，直接用 `Fn::GetAtt` 引用 `DBCluster` 资源的返回属性即可，不需要本数据源；确需用本数据源查询同栈新建的集群时，筛选属性不构成对集群资源的属性引用、不会形成隐式依赖，须用 `DependsOn` 保证集群创建完成后再执行查询。首次查询在部署时执行，栈更新时的刷新行为由 `RefreshOptions` 控制。实际能查到哪些集群取决于云端真实库存与调用方权限，本页仅覆盖模板写法与离线校验，不代表这些已验证。

属性（均为 String、均为可选，依据官方 ROS 数据源页与 `GetResourceType` 属性摘要，来源入口见「官方来源」。`DbClusterId`、`DbType`、`DbVersion`、`Description`、`Expired`、`ResourceGroupId` 是查询筛选条件，`RefreshOptions` 是刷新行为选项而非筛选条件；按通用规则只填写用户要求的条件，不主动补齐其他筛选或默认值）：

- `DbClusterId`：按集群 ID 精确筛选。
- `DbType`：按数据库引擎筛选；本页离线摘要未列出其允许值，使用前按「通用模板与引用规则」的核对顺序查官方 Schema 确认，不臆写取值。
- `DbVersion`：按引擎版本筛选，Schema 摘要列出的允许值为 `["8.0", "5.7", "5.6", "11", "14"]`。筛选引擎时另用 `DbType`。筛选值须与目标集群实际引擎版本一致才能命中。
- `Description`：按集群描述筛选。
- `Expired`：按集群是否过期筛选，允许值 `true`、`false`（字符串）。
- `ResourceGroupId`：按资源组 ID 筛选。
- `RefreshOptions`：栈更新时数据源的刷新策略，允许值 `Always`（栈更新时刷新查询结果）、`Never`（默认，栈更新时不刷新）。

多个筛选条件的组合语义与精确匹配行为未在本页提供的官方摘要中确认，需要精确行为时以官方数据源页与 Schema 为准，不臆写未确认的行为。

字段拼写与大小写易错点：本数据源的筛选属性写作 `DbClusterId`、`DbType`、`DbVersion`（`Db` 中的 b 小写），而 `ALIYUN::POLARDB::DBCluster` 等资源写作 `DBClusterId`、`DBType`、`DBVersion`（`DB` 全大写）。ROS 属性名区分大小写，两套拼写不能互换：把另一类资源的拼写套到本数据源上属于“属性不存在”类的确定性失败，应回到官方字段名修正模板，而不是原样重试。输入与输出同样要分清：筛选属性 `DbClusterId` 是单个 String，返回属性 `DbClusterIds` 是集群 ID 列表，`DBClusters` 是集群详情列表，三者不可混写。

参数约束与属性约束是两层：模板参数的 `AllowedValues` 写在 `Parameters` 下对应参数的定义内，按用户指定限制调用方可传入的取值；资源属性 `DbVersion` 的允许值集合由官方 Schema 决定（本页离线摘要为 `["8.0", "5.7", "5.6", "11", "14"]`）。为筛选参数设置 `AllowedValues` 时应取该属性允许值集合的子集（例如只允许 `"5.7"`），避免把数据源不支持的版本传入 `Properties`；参数约束更严不代表产品只支持这些版本，属性侧的合法取值仍以官方 Schema 为准。

可引用返回属性（用于 `Fn::GetAtt` 或 `Outputs`，只能指向**已声明的本数据源资源**）：`DbClusterIds`（查询到的集群 ID 列表）、`DBClusters`（集群详情对象列表，明细字段结构以官方 Schema 为准）。二者都是列表：其他资源需要单个集群 ID 时，先用 `Fn::GetAtt` 取 `DbClusterIds`，再结合 ROS 元素选择函数（如 `Fn::Select`）按索引取元素传给下游资源的 `DBClusterId`，并先确认列表非空；对空列表取下标会导致部署失败，依赖查询结果的模板应先确认筛选条件能命中目标集群，查询是否命中由部署方在云端核对。不得对参数或伪参数写 `Fn::GetAtt`，也不要为该资源臆造标量返回属性。

完整 ROS JSON 示例（按引擎版本查询已有集群列表，输出集群 ID 列表）：参数 `PrimaryDbVersion` 为 String、`AllowedValues` 为 `["5.7"]`、不设 `Default`，由调用方提供；资源逻辑 ID `Primary` 的 `Properties` 显式写出 `DbVersion` 并用 `Ref` 引用该已声明参数；输出 `PrimaryResult` 用 `{"Fn::GetAtt": ["Primary", "DbClusterIds"]}` 获取已声明资源 `Primary` 的合法返回属性。下例的逻辑 ID `Primary`、参数名与输出名是该场景用户指定的逐字命名，仅适用于该场景；生成其他模板时以用户明确指定的命名为准，不得把示例命名当作通用约定复制：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryDbVersion": {
      "Type": "String",
      "AllowedValues": [
        "5.7"
      ]
    }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::POLARDB::DBClusters",
      "Properties": {
        "DbVersion": {
          "Ref": "PrimaryDbVersion"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "DbClusterIds"] }
    }
  }
}
```

示例说明：

- 本例仅声明一个数据源资源、不创建集群，适用于“集群已存在，按筛选条件查询列表并把结果供后续资源或输出引用”的场景，适用前提是环境中已存在可供查询的 MySQL 5.7 集群。`Properties` 已显式写出，未添加任何未要求的资源、属性、输出或参数元数据，所有参数由调用方提供。
- `DbVersion` 在 Schema 中是可选筛选条件，本例按用户要求经参数引用显式写入，符合“`Ref` 可引用已声明参数”的通用规则。把 `PrimaryDbVersion` 的 `AllowedValues` 限定为 `["5.7"]` 是该场景用户指定的输入约束，本次查询按版本 `5.7` 筛选。其他版本按官方允许值与用户要求填写。
- 输出 `PrimaryResult` 是集群 ID 列表；需要单个集群 ID 时按上文规则用元素选择函数取元素并确认非空，需要集群详情时改取 `DBClusters` 属性，以用户要求为准。查询结果反映查询时点的环境状态；查询是否命中集群、调用方是否具备查询权限由部署方在云端核对，本页仅覆盖模板生成与离线校验。
- 需要附加筛选（如 `DbType`、`ResourceGroupId`）时，在同一 `Properties` 内按上文筛选属性说明追加对应字段，仅补充用户要求或必需的属性；需要按环境条件启用查询或输出时，按用户明确指定使用 ROS 通用 `Conditions` 机制（写法与逐字保留要求同「ALIYUN::POLARDB::AITask（AI 任务）」小节），仅在明确要求时添加，不默认追加。

## 输出与离线校验边界

- 模板应输出集群与端点的标识类属性供后续引用，例如 `DBCluster` 的 `DBClusterId`、`ClusterEndpointId`，`DBClusterEndpoint` 的 `DBEndpointId`，以及按用途选择的连接地址类属性（`PrimaryConnectionString`、`ClusterConnectionString`、端点 `ConnectionString`）；这些资源属性输出一律用 `Fn::GetAtt` 指向已声明资源的合法属性；复用已有集群时，集群 ID 等来自参数的值改用 `Ref` 引用对应已声明参数输出，不得对参数或伪参数写 `Fn::GetAtt`。`Account`、`Database` 没有可用于 `Fn::GetAtt` 的返回属性，`AccountPrivilege` 的官方文档也未列出返回属性，不要为这些资源编造输出；需要端点地址资源的连接信息时用其 `ConnectionString`、`Address`。
- 数据源 `DATASOURCE::POLARDB::DBClusters` 的 `DbClusterIds`（ID 列表）、`DBClusters`（详情列表）是列表类返回属性，同样用 `Fn::GetAtt` 指向已声明的数据源资源；需要单个集群 ID 时结合 `Fn::Select` 等内置函数取列表元素并确认非空，不得对参数或伪参数写 `Fn::GetAtt`，详见该资源小节。
- 离线校验清单：JSON/YAML 语法合法；`ROSTemplateFormatVersion` 为 `2015-09-01`；资源类型属于官方资源清单；`Ref` 目标为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性合法；必填与条件必填字段齐全；用户指定的逻辑 ID、参数名与引用表达式逐字保留。
- 写入后回读模板文件逐项核对：资源类型拼写与官方清单一致；用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留；每个 `Ref` 目标已声明，每个 `Fn::GetAtt` 指向已声明资源的合法属性；用户要求显式写入的取值（即使等于服务默认值）没有遗漏；未要求的可选属性与默认值没有被擅自补齐；用户未授权改动的既有资源保持原样。
- 本地可完成的验证是模板生成与上述 ROS 通用离线校验。可用区库存、引擎与版本支持、节点规格售卖、交换机归属、网络连通性、账号权限生效、部署结果与运行时健康由部署方在云端核对，本页不代表这些已验证。
- 本页未覆盖的属性、枚举与版本差异，编写模板时应查询对应资源的官方 ROS Schema 页面或 `GetResourceType` 元数据确认；无法确认时在交付中说明缺口。

## 官方来源

以下为官方 ROS 资源类型页，是字段必填性、枚举、默认值与可更新性的核对入口；字段名、类型与枚举逐字引用，不翻译标识，中文只解释语义。

- DBCluster：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbcluster>
- Account：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-account>
- Database：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-database>
- DBClusterEndpoint：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpoint>
- DBClusterEndpointAddress：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpointaddress>
- AccountPrivilege：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-accountprivilege>
- DBClusterAccessWhiteList：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusteraccesswhitelist>
- DBNodes：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-dbnodes>
- AITask：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-aitask>（中文官方页，本页 AITask 字段与输出的依据）
- DBClusters（数据源）：<https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-dbclusters>（中文官方页，本页 `DATASOURCE::POLARDB::DBClusters` 字段与输出的依据）
