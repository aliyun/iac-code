# 模板引用规则与离线校验

何时采用：编写或修改 PolarDB 相关 ROS 模板、核对字段必填性与引用表达式、做离线校验时阅读本页。各资源的字段约束与依赖见对应专题；本页只保留跨资源通用的引用与校验规则。

## 引用与依赖规则

- 模板使用 `ROSTemplateFormatVersion: "2015-09-01"`；资源写在 `Resources` 下，参数写在 `Parameters` 下，输出写在 `Outputs` 下。
- `Ref` 可以引用已声明的资源、已声明的参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取**已声明资源**的合法属性，不能把参数或伪参数当作被取属性的资源，也不能获取资源未定义的属性。两者合法目标不同，分别核对，不可混用。
- 依赖优先通过属性引用（`Ref` / `Fn::GetAtt`）表达，ROS 据此推导创建顺序；没有直接属性引用但有时序要求时用 `DependsOn` 显式声明（典型：建库授权与建账号共用同一用户名参数）。
- 新建集群：声明 `DBCluster`，其余资源引用它形成隐式依赖。复用已有集群：不声明 `DBCluster`，把已有集群 ID 作为参数传给各资源的 `DBClusterId`，其余写法不变；不要在模板中重复声明集群。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性的默认值；用户显式要求的取值即使与服务默认一致也要显式写入。修改既有模板时只改动用户要求的资源与属性，保留其余已声明资源（包括非 PolarDB 资源）。
- 资源类型名逐字使用官方清单：端点资源是 `ALIYUN::POLARDB::DBClusterEndpoint`；不要凭 API 术语（如 `DBEndpointId`）或记忆臆造类型名（如 `ALIYUN::POLARDB::DBEndpoint`，该拼写不在官方资源清单中）。不得凭字段名或 API/SDK 参数推断 ROS 属性层级；控制台/OpenAPI 术语仅辅助理解。

## 字段核对顺序

逐级下降，命中即停：① 主入口（`knowledge://clouds/aliyun/products/polardb/polardb.md`）的资源导航与对应专题；② 该资源类型的官方 ROS 资源类型文档（入口见各专题「官方来源」与下文）；③ ROS `GetResourceType` 元数据，或环境提供的原生 IaC 技能的 schema 查询能力。需要精确枚举、必填性、默认值、可更新性或本页未覆盖的新字段时，至少核对到 ②。各级都查不到或渠道不可用时，在交付中如实说明缺口，不臆测取值。

## 参数定义核对

类型、`Default`、`NoEcho`、`AssociationProperty`（及 `AssociationPropertyMetadata`）都写在 `Parameters` 下对应参数的定义内，不是资源属性；用户未要求时不补 `Default` 与关联元数据。复用已有集群、端点等资源时，其 ID 一般以 String 参数传入。口令类输入（如账号密码）用 `NoEcho: true` 的参数传入并遮蔽，不写明文，不得出现在 `Outputs` 或描述中。常见关联类型标识：VPC ID 用 `ALIYUN::ECS::VPC::VPCId`，交换机 ID 用 `ALIYUN::VPC::VSwitch::VSwitchId`，PolarDB 节点规格用 `ALIYUN::POLARDB::DBCluster::DBNodeClass`，选择已有 PolarDB 集群用 `ALIYUN::POLARDB::DBCluster::DBClusterId`；关联元数据仅在用户明确要求时按其指定的字段和值填写。

## 输出选择

- 模板应输出集群与端点的标识类属性供后续引用，例如 `DBCluster` 的 `DBClusterId`、`ClusterEndpointId`，`DBClusterEndpoint` 的 `DBEndpointId`，以及按用途选择的连接地址类属性（`PrimaryConnectionString`、`ClusterConnectionString`、端点 `ConnectionString`）；这些资源属性输出一律用 `Fn::GetAtt` 指向已声明资源的合法属性；复用已有集群时，集群 ID 等来自参数的值改用 `Ref` 引用对应已声明参数输出，不得对参数或伪参数写 `Fn::GetAtt`。`Account`、`Database` 没有可用于 `Fn::GetAtt` 的返回属性，`AccountPrivilege` 的官方文档也未列出返回属性，不要为这些资源编造输出；需要端点地址资源的连接信息时用其 `ConnectionString`、`Address`，需要应用连接地址时用 `ApplicationEndpointAddress` 的 `PrivateEndpoint`、`PublicEndpoint`（见[选择端点与连接地址](knowledge://clouds/aliyun/products/polardb/endpoint-address.md)）。
- 数据源 `DATASOURCE::POLARDB::DBClusters` 的 `DbClusterIds`（ID 列表）、`DBClusters`（详情列表）是列表类返回属性，同样用 `Fn::GetAtt` 指向已声明的数据源资源；需要单个集群 ID 时结合 `Fn::Select` 等内置函数取列表元素并确认非空，详见[查询已有集群列表](knowledge://clouds/aliyun/products/polardb/cluster-datasource.md)。
- `ALIYUN::POLARDB::Backup` 的 `BackupJobId`（备份任务 ID）、`DBClusterId`（所属集群 ID）是标量返回属性，同样用 `Fn::GetAtt` 指向已声明的备份资源，详见[为已有集群发起备份](knowledge://clouds/aliyun/products/polardb/backup.md)。

## 离线校验清单与云端边界

- 工具选择：模板生成与校验优先使用环境提供的原生阿里云 IaC 技能（如 `iac-aliyun`）及其模板校验能力；本地校验用 JSON/YAML 解析器检查语法，再用脚本核对 `Ref` / `Fn::GetAtt` 目标是否已声明、属性是否在该资源的返回属性列表内。
- 离线校验清单：JSON/YAML 语法合法；`ROSTemplateFormatVersion` 为 `2015-09-01`；资源类型属于官方资源清单；`Ref` 目标为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性合法；必填与条件必填字段齐全；用户指定的逻辑 ID、参数名与引用表达式逐字保留。
- 本地可完成的验证是模板生成与上述 ROS 通用离线校验，校验不等于部署：未经用户明确要求不调用预览、部署或任何云端变更接口；任务限制联网时只用已验证离线知识完成模板，不发起网络请求，并把未确认字段列入交付说明。可用区库存、引擎与版本支持、节点规格售卖、交换机归属、网络连通性、账号权限生效、部署结果与运行时健康由部署方在云端核对，本页不代表这些已验证。
- 本页未覆盖的属性、枚举与版本差异，编写模板时应查询对应资源的官方 ROS Schema 页面或 `GetResourceType` 元数据确认；无法确认时在交付中说明缺口。

## 官方来源

以下为官方 ROS 资源类型页，是字段必填性、枚举、默认值与可更新性的核对入口；字段名、类型与枚举逐字引用，不翻译标识，中文只解释语义。

- 产品文档：<https://help.aliyun.com/zh/polardb/>
- DBCluster：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbcluster>
- Account：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-account>
- Database：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-database>
- DBClusterEndpoint：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpoint>
- DBClusterEndpointAddress：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpointaddress>
- ApplicationEndpointAddress：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-applicationendpointaddress>
- AccountPrivilege：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-accountprivilege>
- DBClusterAccessWhiteList：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusteraccesswhitelist>
- DBNodes：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbnodes>
- AITask：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-aitask>
- Backup：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-backup>
- DBClusters（数据源）：<https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-dbclusters>
