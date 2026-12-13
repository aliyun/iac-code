# 云原生数据库 PolarDB

PolarDB 是阿里巴巴自研的云原生关系型数据库，采用计算存储分离架构，100% 兼容 MySQL 和 PostgreSQL 生态、高度兼容 Oracle 语法（[产品文档](https://help.aliyun.com/zh/polardb/)），常用引擎为 MySQL。在 ROS（资源编排服务）中以集群为组织单位：数据库、账号与授权、连接端点、连接地址和访问白名单都归属某个集群，通过集群 ID（`DBClusterId`）关联。本页是产品入口，给出核心选型与导航；字段约束、依赖写法与示例片段见各专题。引擎与版本组合、节点规格售卖、可用区库存、网络连通性、账号权限生效与部署结果由部署方在云端核对，本页不代表这些已验证。

## 核心选型与关键约束

- **新建 vs 复用集群**：新建声明 `ALIYUN::POLARDB::DBCluster`（`DBType`、`DBVersion`、`DBNodeClass`、`PayType` 必填且创建后不可更新）；复用已有集群不声明集群资源，集群 ID 以 String 参数传入。按条件动态发现已有集群用 `DATASOURCE::POLARDB::DBClusters`。详见[管理集群、节点与访问白名单](knowledge://clouds/aliyun/products/polardb/cluster-and-network.md)、[查询已有集群列表](knowledge://clouds/aliyun/products/polardb/cluster-datasource.md)。
- **内网 vs 公网**：只需内网访问时，声明集群或自定义端点即获得内网连接地址，不声明地址资源；显式需要公网地址或变更已有私网地址时才声明 `DBClusterEndpointAddress`（`NetType` 可选、官方默认 `Public`）。
- **集群端点地址 vs 应用连接地址**：为集群访问端点管理地址用 `DBClusterEndpointAddress`（引用 `DBClusterId` + `DBEndpointId`）；为已有集群下应用的端点申请连接地址用 `ALIYUN::POLARDB::ApplicationEndpointAddress`（引用 `ApplicationId` + `EndpointId`，`NetType` 必填、官方 Schema 允许值 `Public`，输出 `PrivateEndpoint`、`PublicEndpoint`）；它只附加地址，不创建集群、应用或集群端点，部署后按 `PublicEndpoint` 核对生成的连接地址。两类地址的 ID 字段与适用场景不可互换，前置条件与边界见[选择端点与连接地址](knowledge://clouds/aliyun/products/polardb/endpoint-address.md)。
- **账号与授权**：`Account.AccountType` 默认 `Super`（高权限账号），需要普通账号或库级最小权限授权必须显式写 `Normal`；建库内嵌授权与独立 `AccountPrivilege` 二选一，同一账号—数据库组合只在一处表达。详见[建库、账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privilege.md)。
- **白名单**：建集群时一次性设置用 `DBCluster.SecurityIPList`（创建后不可更新）；创建后调整用 `DBClusterAccessWhiteList`（`SecurityIps` 可更新）。同一集群只在一处管理，白名单限制为实际应用网段。
- **按需能力**：开通 PolarDB for AI 用 `AITask`（集群与数据库账号须已存在，见[开通 PolarDB for AI](knowledge://clouds/aliyun/products/polardb/ai-task.md)）；对既有集群发起备份用 `Backup`（不创建、不修改集群，见[为已有集群发起备份](knowledge://clouds/aliyun/products/polardb/backup.md)）。两者仅在用户明确要求时声明，常规编排不默认追加。

## 资源导航

按需求先定位资源，再进对应专题核对必填性、枚举、可更新性与返回属性；跨资源引用与校验规则见[模板引用规则与离线校验](knowledge://clouds/aliyun/products/polardb/template-rules.md)。表中“选用条件”是按需声明的取舍，不是产品能力限制。

| 资源类型 | 用途与选用条件 | 专题 |
| --- | --- | --- |
| `ALIYUN::POLARDB::DBCluster` | 新建集群；复用已有集群时不声明 | [集群、节点与白名单](knowledge://clouds/aliyun/products/polardb/cluster-and-network.md) |
| `ALIYUN::POLARDB::DBNodes` | 仅用户明确要求显式新增/管理节点时声明 | [集群、节点与白名单](knowledge://clouds/aliyun/products/polardb/cluster-and-network.md) |
| `ALIYUN::POLARDB::DBClusterAccessWhiteList` | 独立管理白名单分组、创建后调整白名单 | [集群、节点与白名单](knowledge://clouds/aliyun/products/polardb/cluster-and-network.md) |
| `ALIYUN::POLARDB::Database` | 集群内建库，可附带账号授权 | [建库、账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privilege.md) |
| `ALIYUN::POLARDB::Account` | 创建数据库账号；账号已存在时不重复创建 | [建库、账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privilege.md) |
| `ALIYUN::POLARDB::AccountPrivilege` | 独立声明账号对库的授权 | [建库、账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privilege.md) |
| `ALIYUN::POLARDB::DBClusterEndpoint` | 需要独立流量入口（如只读入口）时创建自定义端点 | [选择端点与连接地址](knowledge://clouds/aliyun/products/polardb/endpoint-address.md) |
| `ALIYUN::POLARDB::DBClusterEndpointAddress` | 集群端点公网地址、变更已有私网地址 | [选择端点与连接地址](knowledge://clouds/aliyun/products/polardb/endpoint-address.md) |
| `ALIYUN::POLARDB::ApplicationEndpointAddress` | 集群与应用已存在，为应用端点申请连接地址 | [选择端点与连接地址](knowledge://clouds/aliyun/products/polardb/endpoint-address.md) |
| `ALIYUN::POLARDB::AITask` | 为既有集群开通 PolarDB for AI | [开通 PolarDB for AI](knowledge://clouds/aliyun/products/polardb/ai-task.md) |
| `ALIYUN::POLARDB::Backup` | 对既有集群发起备份任务 | [为已有集群发起备份](knowledge://clouds/aliyun/products/polardb/backup.md) |
| `DATASOURCE::POLARDB::DBClusters` | 按筛选条件查询已有集群列表（只读） | [查询已有集群列表](knowledge://clouds/aliyun/products/polardb/cluster-datasource.md) |

## 典型编排与引用规则

典型编排：新建或复用集群 → 创建数据库与账号并授权 → 配置集群连接端点（仅需公网时再管理连接地址）→ 收紧访问白名单；模板应输出集群与端点的标识类属性供后续引用。依赖优先用 `Ref` / `Fn::GetAtt` 属性引用表达，无属性引用的时序要求用 `DependsOn`；`Ref` 可指向已声明资源、参数或伪参数，`Fn::GetAtt` 只能取已声明资源的合法返回属性。字段核对顺序、参数元数据位置、输出选择与离线校验清单见[模板引用规则与离线校验](knowledge://clouds/aliyun/products/polardb/template-rules.md)。
