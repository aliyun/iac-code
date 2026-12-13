# 选择端点与连接地址

何时采用：需要自定义集群访问端点、为集群端点申请公网地址或变更私网地址、为已有集群下应用的端点申请连接地址时阅读本页。只需内网访问时，声明集群或自定义端点即可获得内网连接地址，不声明地址资源。三类资源的引用对象与适用场景见下文边界说明。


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
- `ConnectionStringPrefix`（String，可选，可更新）：地址前缀，只能包含小写字母、数字和连字符（`-`），必须以字母开头、不能以连字符结尾；英文官方页对长度的表述是“超过 6 个字符”，精确长度范围使用前以目标官方 Schema 核对。

可引用返回属性：`ConnectionString`（连接地址）、`Address`（IP 地址）。外网地址本身不授予数据库访问权限，连接仍受账号授权、IP 白名单和网络策略约束。

## ALIYUN::POLARDB::ApplicationEndpointAddress（应用连接地址）

为已有 PolarDB 集群下某个应用（Application）的端点申请连接地址。官方类型说明写作“创建集群公网连接地址”，但属性只接受应用与端点标识，因此按“应用端点的公网连接地址”使用，不要与集群端点地址资源混用。典型场景：集群与应用均已存在，需要让客户端经公网访问该应用的端点时，声明本资源为其生成连接地址。仅在用户明确要求为集群下的应用申请连接地址时声明，常规集群编排不默认追加。本资源不创建集群、不创建应用，也不创建集群访问端点；新建集群用 `ALIYUN::POLARDB::DBCluster`，集群自定义端点用 `ALIYUN::POLARDB::DBClusterEndpoint`。

前置条件（环境条件，部署前逐项确认）：

- 目标集群与应用须已存在：`ApplicationId` 指向的应用已创建并归属目标集群；应用与集群的归属关系由调用方在云端确认，本资源不以 `DBClusterId` 为属性。应用的创建与管理体系不在本页覆盖范围内，对应资源类型以官方 ROS 资源目录核对，不臆造类型名。
- `EndpointId` 指向该应用下已存在的端点；端点标识由调用方提供，不是集群端点的 `DBEndpointId`。
- 网络类型：`NetType` 必填。官方资源定义（`GetResourceType` 的 `AllowedValues`）给出的允许值为 `Public`（申请公网连接地址）；该定义未列出其他取值，不要臆造 `Private` 等值，也不要因返回属性含 `PrivateEndpoint` 就推断输入支持 `Private`；其他网络类型是否支持以官方资源定义为准。即使取值就是 `Public` 也要显式提供，这与 `DBClusterEndpointAddress` 中可选、默认 `Public` 不同。
- 复用已有应用与同栈创建的取舍：复用已有应用时不声明集群与应用资源，`ApplicationId`、`EndpointId` 由 String 参数传入，参数传入不会形成对同栈资源的隐式依赖，标识与归属须在部署前于云端确认；确需同栈创建应用时，先按官方 ROS 资源目录确认应用及其端点的创建资源类型与返回属性（本页未覆盖，不臆造类型名），再用属性引用或 `DependsOn` 把本资源排在应用与端点创建之后，不能靠参数传入保证先后顺序。
- 用户明确要求按环境条件（如生产与预发）启用本资源或输出时，使用 ROS 通用 `Conditions` 机制：条件用 `Fn::Equals` 比较环境参数与给定环境值，同一条件要同时声明在资源与引用它的输出上，避免资源被条件跳过而输出仍无条件引用（写法见[开通 PolarDB for AI](knowledge://clouds/aliyun/products/polardb/ai-task.md)专题）；条件名、比较取值与操作数顺序逐字按用户指定，仅在明确要求时添加。
- 官方资源页的属性表只列出 `ApplicationId`、`EndpointId`、`NetType` 三项，没有 `DBClusterId` 等集群字段，不要凭集群资源的惯例追加；其他部署模式的条件必填项与地域差异未在本页确认，使用前按[模板引用规则与离线校验](knowledge://clouds/aliyun/products/polardb/template-rules.md)的核对顺序查询官方 ROS Schema 或 `GetResourceType` 元数据。
- 目标地域与应用形态对本资源的支持、地址实际生成结果由部署方在云端核对，本页仅覆盖模板写法与离线校验。

属性（均为 String、均必填，官方属性表标注创建后不可更新；字段定义见[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-applicationendpointaddress)）：

- `ApplicationId`：应用 ID。
- `EndpointId`：端点 ID。官方中文页描述为“连接地址 ID”，英文资源定义为 “The id of the endpoint”；取值须是调用方在云端确认的该应用侧端点标识，不要用集群端点资源的 `DBEndpointId` 顶替。
- `NetType`：申请连接地址的网络类型，官方允许值 `Public`。

三个属性都不可更新：更换应用、端点或网络类型不能靠更新栈完成，需按资源替换评估影响，并在替换后重新核对生成的连接地址，不要按可更新属性设计变更路径。

可引用返回属性（输出检查点）：`PrivateEndpoint`（官方描述为 VPC 接入点）、`PublicEndpoint`（官方描述为公网接入点）。部署后据此核对生成的连接地址：申请公网地址时核对 `PublicEndpoint` 是否生成且非空、取值是否为符合预期的连接地址；两个返回属性都可用 `Fn::GetAtt` 指向已声明的本类型资源输出，不要臆造其他输出。官方「返回值」只列出上述两个 `Fn::GetAtt` 属性，未定义资源级 `Ref` 的返回值：用户明确要求输出写 `Ref` 时，按 ROS 通用规则把 `Ref` 指向已声明的本资源并逐字保留其指定表达式，返回值语义以官方定义与云端结果为准；需要连接地址字符串时优先用 `Fn::GetAtt` 取上述返回属性。核对时以客户端实际使用的连接串与 `PublicEndpoint` 一致为准；官方未说明 `PrivateEndpoint` 的生成条件，按云端实际返回记录。公网地址本身不授予数据库访问权限，连接仍受账号授权、IP 白名单和网络策略约束，地址生成后仍需按[管理集群、节点与访问白名单](knowledge://clouds/aliyun/products/polardb/cluster-and-network.md)确认应用网段已放通。

最短引用片段（占位符，逻辑 ID 与参数名以用户指定为准）：

```json
"Properties": {
  "ApplicationId": { "Ref": "<应用ID参数>" },
  "EndpointId": { "Ref": "<端点ID参数>" },
  "NetType": { "Ref": "<网络类型参数>" }
}
```

输出连接地址用 `{ "Fn::GetAtt": ["<资源逻辑ID>", "PublicEndpoint"] }`（或 `PrivateEndpoint`）。

与集群连接地址的边界（两类地址不可互换）：

- `ALIYUN::POLARDB::DBClusterEndpointAddress` 管理**集群访问端点**的地址，引用 `DBClusterId` + `DBEndpointId`；`NetType` 可选、官方默认 `Public`，允许 `Public`、`Private`（`Private` 用于变更已有私网地址）。
- `ALIYUN::POLARDB::ApplicationEndpointAddress` 管理**应用端点**的地址，引用 `ApplicationId` + `EndpointId`；`NetType` 必填，官方允许值仅 `Public`。
- 为集群端点申请地址不要用本资源；为应用端点申请地址不要用 `DBClusterEndpointAddress`。两组 ID 字段名不同，填错属于“属性不存在/标识不匹配”类错误，应回到官方字段名与标识来源修正，而不是原样重试。
- 报错后按类型定位再改，不原样重试：`NetType` 取值不合法先核对官方 `AllowedValues`（当前仅 `Public`），不要改成 `Private` 再试；报应用或端点不存在时回到云端确认 `ApplicationId`、`EndpointId` 的归属与标识来源；需要精确枚举或本页未覆盖的字段时按核对顺序查官方资源页与 `GetResourceType`，查不到就在交付中说明缺口。

## 官方来源

- DBClusterEndpoint：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpoint>
- DBClusterEndpointAddress：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpointaddress>
- ApplicationEndpointAddress：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-applicationendpointaddress>（中文官方页）
