# 云原生数据库 PolarDB

PolarDB 是阿里云自研的云原生关系型数据库，采用计算存储分离架构，100% 兼容 MySQL/PostgreSQL 生态，高度兼容 Oracle 语法（[产品指南](https://help.aliyun.com/zh/polardb/)）。ROS 通常以集群为依赖中心：数据库、账号、端点、白名单、AI 与节点扩容均关联集群；典型顺序为新建/复用集群 → 建库建账号授权 → 配置访问 → 按需扩展。

## 核心选型：新建、复用还是查询

- **新建集群**：`ALIYUN::POLARDB::DBCluster` 是周边资源的依赖根；引擎、版本、规格、网络须先规划，见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- **复用集群**：不声明 `DBCluster`，已有集群 ID 经 String 参数传入；同栈新建则用属性引用形成依赖。
- **新建或复用 GDN**：已有主集群时先查既有 GDN；确认无可复用对象再用 `ALIYUN::POLARDB::GlobalDatabaseNetwork`，其 `DbClusterId` 锚定主集群且不可更新，不能靠栈更新原地换主集群。见[新建与复用 GDN](knowledge://clouds/aliyun/products/polardb/create-global-database-network.md)。
- **动态发现**：集群用 `DATASOURCE::POLARDB::DBClusters`；GDN 用列表/详情数据源，均只读。规格用 `DATASOURCE::POLARDB::DBNodeClasses`；参数模板用对应数据源。
- **参数模板**：新建仅 MySQL，见[创建与排查](knowledge://clouds/aliyun/products/polardb/create-parameter-group.md)；查询见[列表](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md)与[详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)。

## 资源导航

| 资源类型 | 用途与选择条件 | 依赖或关键约束 | 专题 |
| --- | --- | --- | --- |
| `ALIYUN::POLARDB::DBCluster` | 新建集群；复用时不声明 | 引擎、版本、规格、网络创建时确定且不可更新 | [创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::DBNodes` | 明确要求扩容时新增节点 | 依赖集群；初始规格由 `DBCluster.DBNodeClass` 决定 | [节点扩容](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::Database` | 集群内建库，可附带授权；只需授权时改用 `AccountPrivilege` | 依赖集群；内嵌授权引用账号名 | [建库与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::Account` | 创建集群账号；已有账号不重复建 | 依赖集群 | [账号](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::AccountPrivilege` | 独立授权；与 `Database` 内嵌授权二选一 | 引用集群、账号名与库名 | [授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::DBClusterEndpoint` | 默认端点不满足时创建自定义端点 | 依赖集群 | [端点](knowledge://clouds/aliyun/products/polardb/endpoints-and-access.md) |
| `ALIYUN::POLARDB::DBClusterEndpointAddress` | 申请公网或变更私网地址；只需内网时不声明 | 依赖集群及端点 `DBEndpointId` | [地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-access.md) |
| `ALIYUN::POLARDB::DBClusterAccessWhiteList` | 独立管理或后续调整白名单分组 | 依赖集群；建集群一次性设置可用 `SecurityIPList` | [白名单](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::GlobalSecurityIPGroup` | 多集群统一维护访问来源模板 | 不依赖同栈集群；创建不等于绑定 | [全局模板](knowledge://clouds/aliyun/products/polardb/manage-global-ip-whitelist.md) |
| `ALIYUN::POLARDB::AITask` | 为既有集群开通 PolarDB for AI，不创建集群/库/账号 | 依赖集群、数据库账号与 AI 节点；按需声明 | [开通 AI](knowledge://clouds/aliyun/products/polardb/enable-ai-task.md) |
| `ALIYUN::POLARDB::Extensions` | 为集群内单库或多库安装扩展；账号与库须就绪 | 集群 ID、账号名与库名列表必填不可更新；无返回属性 | [扩展](knowledge://clouds/aliyun/products/polardb/install-extensions.md) |
| `ALIYUN::POLARDB::ParameterGroup` | 为 MySQL 5.6/5.7/8.0 集群创建参数模板 | 不依赖同栈集群；资源不可更新 | [创建](knowledge://clouds/aliyun/products/polardb/create-parameter-group.md) |
| `ALIYUN::POLARDB::GlobalDatabaseNetwork` | 以主集群为锚点新建 GDN；已有合适 GDN 时复用 ID，不声明本资源，也不创建主集群 | `DbClusterId` 必填不可更新；同栈集群用属性引用，既有集群用参数 | [创建与排查](knowledge://clouds/aliyun/products/polardb/create-global-database-network.md) |
| `DATASOURCE::POLARDB::DBClusters` | 只读查询已有集群列表 | 集群须已存在；输出列表 | [集群查询](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md) |
| `DATASOURCE::POLARDB::DBNodeClasses` | 新建前只读查可售规格，不等于查集群 | `PayType` 必填；指定 `DBType` 时须同时指定 `DBVersion` | [规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md) |
| `DATASOURCE::POLARDB::GlobalDatabaseNetworks` | 未知 GDN ID 或按成员集群筛选时列当前账号 GDN | 筛选可选；`RefreshOptions` 默认 `Never`；输出 ID/详情列表 | [GDN 列表](knowledge://clouds/aliyun/products/polardb/query-global-database-networks.md) |
| `DATASOURCE::POLARDB::GlobalDatabaseNetwork` | 按已知 `GdnId` 只读核对单个 GDN | GDN 须已存在；可查成员与连接，不做管理变更 | [GDN 详情](knowledge://clouds/aliyun/products/polardb/query-global-database-network.md) |
| `DATASOURCE::POLARDB::ParameterGroups` | 模板 ID 未知时只读列候选 | 筛选可选；输出列表 | [模板列表](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md) |
| `DATASOURCE::POLARDB::ParameterGroup` | 按已知 ID 查参数模板详情 | `ParameterGroupId` 必填；输出含 `Parameters`、`ForceRestart` | [模板详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md) |

## 跨资源共性规则

- `Ref` 可引用已声明资源、参数或支持的伪参数；`Fn::GetAtt` 只能读取已声明资源的合法返回属性，不能用于参数或伪参数，不为无返回属性的资源臆造输出。
- 属性引用形成隐式依赖；名称字符串经参数传递不形成依赖，有时序要求时用 `DependsOn`。
- 口令经 `NoEcho: true` 的 String 参数传入，不写明文或输出。
- 可选属性按需填写；用户显式要求的取值即使等于服务默认值也显式写入。`AssociationProperty` 等关联元数据仅按用户要求设置。
- 复用已有资源时 ID 经 String 参数传入；不要对 ID 参数使用 `Fn::GetAtt`。

## 字段核对与失败判断

- 依次核对本页与专题、官方 ROS 资源页、`GetResourceType` 或 schema；未核实的枚举、必填、默认值和可更新性不臆测，也不凭 API/SDK 字段名推断。
- 元数据/文档工具的临时性失败（DNS、超时、服务暂不可用）不代表资源或接口不存在：如实报告，降级到已验证离线知识并标注未确认项；拼写、枚举、必填缺失等确定性错误回官方 Schema 核对后修正，不靠重试解决。
- 地域与引擎支持、规格库存、网络连通、权限及部署结果由部署方在云端核对。
