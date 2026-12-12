# 云原生数据库 PolarDB

PolarDB 是阿里云自研的云原生关系型数据库，采用计算存储分离架构，100% 兼容 MySQL/PostgreSQL 生态，高度兼容 Oracle 语法（[产品指南](https://help.aliyun.com/zh/polardb/)）。ROS 编排以集群为组织单位：数据库、账号授权、端点、白名单、AI 与节点扩容都经 `DBClusterId` 关联；典型顺序：新建/复用集群 → 建库建账号授权 → 配置端点与白名单 → 按需开通 AI 或扩容。

## 核心选型：新建、复用还是查询

- **新建集群**：`ALIYUN::POLARDB::DBCluster` 是其余资源的依赖根；引擎、版本、规格、网络创建时确定且不可更新，先规划再创建，见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- **复用已有集群**：不声明 `DBCluster`，已知集群 ID 经 String 参数传入各资源的 `DBClusterId`。
- **动态发现已有资源**：集群用 `DATASOURCE::POLARDB::DBClusters`；GDN ID 未知或只知成员集群 ID 时用 `DATASOURCE::POLARDB::GlobalDatabaseNetworks` 列账号下 GDN。见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)与[GDN 列表](knowledge://clouds/aliyun/products/polardb/query-global-database-networks.md)。
- **先查可售规格再新建**：`DATASOURCE::POLARDB::DBNodeClasses` 按可用区、引擎版本与 `PayType`（必填）只读查可售规格，输出驱动 `DBNodeClass`，见[规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md)。
- **参数模板**：新建仅 MySQL，见[创建与排查](knowledge://clouds/aliyun/products/polardb/create-parameter-group.md)；查询见[模板](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md)与[详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)。

## 资源导航

| 资源类型 | 用途与何时声明 | 依赖 | 专题 |
| --- | --- | --- | --- |
| `ALIYUN::POLARDB::DBCluster` | 新建集群（引擎、版本、规格、网络、白名单）；复用集群时不声明 | `VpcId`/`VSwitchId` 指定网络 | [复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::DBNodes` | 为集群新增节点；仅明确要求时声明，初始规格见 `DBCluster.DBNodeClass` | 依赖集群 | [复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::Database` | 集群内建库可附带授权；库已存在只需授权时改用 `AccountPrivilege` | 依赖集群；内嵌授权引用账号名 | [建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::Account` | 集群内创建账号；账号已存在不重复创建，只做授权 | 依赖集群 | [建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::AccountPrivilege` | 独立管理账号授权；与 `Database` 内嵌授权二选一 | 引用集群、账号名与库名 | [建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::DBClusterEndpoint` | 自定义访问端点（如只读）；默认地址已满足时不新增 | 依赖集群 | [连接端点与访问地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-access.md) |
| `ALIYUN::POLARDB::DBClusterEndpointAddress` | 申请公网地址或变更私网地址；只需内网时不声明 | 引用集群与端点 `DBEndpointId` | [连接端点与访问地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-access.md) |
| `ALIYUN::POLARDB::DBClusterAccessWhiteList` | 独立管理白名单分组或创建后调整；建集群时一次性设置用 `DBCluster.SecurityIPList` | 依赖集群 | [复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::GlobalSecurityIPGroup` | 多集群统一维护同一套访问来源时用全局模板 | 不依赖同栈集群；创建不等于已绑定集群 | [全局模板](knowledge://clouds/aliyun/products/polardb/manage-global-ip-whitelist.md) |
| `ALIYUN::POLARDB::AITask` | 为既有集群开通 PolarDB for AI；仅明确要求时声明，不创建集群/库/账号 | 依赖集群、数据库账号与 AI 节点 | [开通 AI](knowledge://clouds/aliyun/products/polardb/enable-ai-task.md) |
| `ALIYUN::POLARDB::Extensions` | 为集群内库安装扩展，可单库或多库；仅明确要求时声明，账号与库须就绪 | 集群 ID、账号名与库名列表必填不可更新；无返回属性 | [扩展](knowledge://clouds/aliyun/products/polardb/install-extensions.md) |
| `ALIYUN::POLARDB::ParameterGroup` | 为 MySQL 5.6/5.7/8.0 集群创建参数模板；不可更新 | 不依赖同栈集群 | [创建](knowledge://clouds/aliyun/products/polardb/create-parameter-group.md) |
| `DATASOURCE::POLARDB::DBClusters` | 按条件只读查询已有集群列表，供下游或输出引用 | 集群须已存在；输出列表 | [集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md) |
| `DATASOURCE::POLARDB::GlobalDatabaseNetworks` | GDN ID 未知或只知成员集群 ID 时列当前账号 GDN | 筛选可选；不填列全部；`RefreshOptions` 默认 `Never`；输出 `GdnIds`/详情 | [GDN 列表](knowledge://clouds/aliyun/products/polardb/query-global-database-networks.md) |
| `DATASOURCE::POLARDB::GlobalDatabaseNetwork` | 按已知 `GdnId` 只读查当前账号下单个 GDN，核对成员与连接 | GDN 须已存在；只读不改动 | [GDN 详情](knowledge://clouds/aliyun/products/polardb/query-global-database-network.md) |
| `DATASOURCE::POLARDB::DBNodeClasses` | 新建前按条件查可售规格；查规格不等于查集群 | `PayType` 必填；指定 `DBType` 须同时指定 `DBVersion`；输出列表 | [规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md) |
| `DATASOURCE::POLARDB::ParameterGroups` | 模板 ID 未知时列候选 | 筛选可选；输出列表；描述互换见专题 | [模板](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md) |
| `DATASOURCE::POLARDB::ParameterGroup` | 按已知 ID 查详情，核对版本与重启 | `ParameterGroupId` 必填；输出含 `Parameters` 与 `ForceRestart` | [详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md) |

## 跨资源共性规则

- `Ref` 指向已声明资源、参数或支持的伪参数；`Fn::GetAtt` 只能指向**已声明资源**的合法返回属性，不能作用于参数或伪参数，不为无返回属性的资源臆造输出。
- 属性引用形成隐式依赖，ROS 据此推导创建顺序；名称字符串（账号名、库名等）经参数传递不形成依赖，有时序要求时用 `DependsOn` 显式排序（例见授权专题）。
- 口令类输入一律经 `NoEcho: true` 的 String 参数传入并遮蔽，不写明文，不出现在 `Outputs` 或描述中。
- 可选属性按需填写，不主动补默认值；用户显式要求的取值即使等于服务默认值也显式写入。
- 复用已有资源时 ID 经 String 参数传入；`AssociationProperty` 等关联元数据仅在用户明确要求时按其指定的字段和值填写（常用标识见[集群专题](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)）。

## 字段核对与失败判断

- 核对顺序：本页与专题 → 官方 ROS 资源页 → `GetResourceType` 或 schema；未核对到官方定义的枚举、必填、默认值、可更新性或字段不臆测，不凭字段名或 API/SDK 参数推断；查不到时如实说明缺口。
- 元数据/文档工具的临时性失败（DNS、超时、服务暂不可用）不代表资源或接口不存在：如实报告，降级到已验证离线知识并标注未确认项；拼写、枚举、必填缺失等确定性错误回官方 Schema 核对后修正，不靠重试解决。
- 引擎与版本可用性、规格售卖、可用区库存、网络连通性、账号权限生效与部署结果由部署方在云端核对，本库只覆盖模板写法与离线判断。
