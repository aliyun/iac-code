# 云原生数据库 PolarDB

PolarDB 是阿里云自研的云原生关系型数据库，采用计算存储分离架构，100% 兼容 MySQL 和 PostgreSQL 生态，高度兼容 Oracle 语法（[产品指南](https://help.aliyun.com/zh/polardb/)）。在 ROS（资源编排服务）中以集群为组织单位：数据库、账号与授权、连接端点与地址、访问白名单、AI 任务与节点扩容都归属于某个集群，通过集群 ID（`DBClusterId`）关联。典型编排顺序：新建或复用集群 → 建库、建账号并授权 → 按需配置连接端点与白名单 → 按需开通 AI 或扩容节点。

## 核心选型：新建、复用还是查询

- **新建集群**：声明 `ALIYUN::POLARDB::DBCluster`，它是其余资源的依赖根；引擎、版本、规格、网络在创建时确定且不可更新，先规划再创建，见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- **复用已有集群**：不声明 `DBCluster`，把已知集群 ID 作为 String 参数传给各资源的 `DBClusterId`，不要在模板中重复声明集群。
- **动态发现已有集群**：用 `DATASOURCE::POLARDB::DBClusters` 只读查询，不创建、不修改集群；同栈新建集群时直接引用集群返回属性即可，无需数据源，见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)。
- **先查可售规格再新建**：新建集群前用 `DATASOURCE::POLARDB::DBNodeClasses` 按可用区、引擎版本与付费类型（`PayType` 必填）只读查询当前可售卖节点规格，用输出驱动 `DBNodeClass` 选择而非写死取值，见[查询可售卖节点规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md)。
- **调整参数前先查参数模板**：复用既有集群时，按已知模板 ID 用 `DATASOURCE::POLARDB::ParameterGroup` 只读查询单个模板详情，判断引擎版本匹配与是否需重启；不创建、不修改模板或集群，见[查询参数模板详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)。

## 资源导航

| 资源类型 | 用途与何时声明 | 依赖 | 专题 |
| --- | --- | --- | --- |
| `ALIYUN::POLARDB::DBCluster` | 新建集群（引擎、版本、规格、网络、白名单）；复用已有集群时不声明 | `VpcId`/`VSwitchId` 指定集群网络 | [集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::DBNodes` | 为集群新增节点；仅明确要求管理节点时声明，新建集群规格已由 `DBCluster.DBNodeClass` 描述 | 依赖集群 | [集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::Database` | 集群内建库，可附带账号授权；库已存在、只需授权时改用 `AccountPrivilege` | 依赖集群；内嵌授权引用账号名 | [建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::Account` | 集群内创建数据库账号；账号已存在时不重复创建，只做授权 | 依赖集群 | [建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::AccountPrivilege` | 独立管理账号对数据库的授权；与 `Database` 内嵌授权二选一 | 引用集群、账号名与库名 | [建库、建账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privileges.md) |
| `ALIYUN::POLARDB::DBClusterEndpoint` | 自定义访问端点（如只读入口）；默认集群地址已满足时不新增 | 依赖集群 | [连接端点与访问地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-access.md) |
| `ALIYUN::POLARDB::DBClusterEndpointAddress` | 申请公网地址或变更已有私网地址；只需内网访问时不声明 | 引用集群与端点 `DBEndpointId` | [连接端点与访问地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-access.md) |
| `ALIYUN::POLARDB::DBClusterAccessWhiteList` | 独立管理白名单分组、创建后调整白名单；建集群时一次性设置可用 `DBCluster.SecurityIPList` | 依赖集群 | [集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md) |
| `ALIYUN::POLARDB::AITask` | 为既有集群开通 PolarDB for AI；仅明确要求时声明，不创建集群、数据库或账号 | 依赖集群、已存在的数据库账号与 AI 节点 | [开通 AI](knowledge://clouds/aliyun/products/polardb/enable-ai-task.md) |
| `ALIYUN::POLARDB::Extensions` | 为集群内数据库安装扩展（插件），支持单库或多库批量；仅明确要求安装时声明，账号与目标库须已就绪 | 引用集群 ID、账号名与库名列表，必填且不可更新；无返回属性 | [安装数据库扩展](knowledge://clouds/aliyun/products/polardb/install-extensions.md) |
| `DATASOURCE::POLARDB::DBClusters` | 按筛选条件查询已有集群列表，结果供下游资源或输出引用；只读 | 前提是集群已存在；输出为列表 | [查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md) |
| `DATASOURCE::POLARDB::DBNodeClasses` | 新建集群前按条件查询当前可售卖节点规格，供规格选型；只读，查规格不等于查集群 | `PayType` 必填；指定 `DBType` 时须同时指定 `DBVersion`；输出 `DBNodeClassIds`/`DBNodeClasses` 为列表 | [查询可售卖节点规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md) |
| `DATASOURCE::POLARDB::ParameterGroup` | 调整参数前按已知模板 ID 只读查询目标地域单个参数模板详情，核对引擎版本匹配与是否需重启；不创建、不修改模板或集群 | `ParameterGroupId` 必填；`RefreshOptions` 默认 `Never`（栈更新时不刷新）；输出含 `Parameters`/`DbType`/`DbVersion`/`ForceRestart` 等 | [查询参数模板详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md) |

## 跨资源共性规则

- `Ref` 的目标是已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 只能指向**已声明资源**的合法返回属性，不能作用于参数或伪参数，也不要为无返回属性的资源臆造输出。
- 属性引用形成隐式依赖，ROS 据此推导创建顺序；名称字符串（账号名、库名等）经参数传递不形成依赖，有时序要求时用 `DependsOn` 显式排序（典型：建库授权与建账号共用同一用户名参数）。
- 口令类输入一律经 `NoEcho: true` 的 String 参数传入并遮蔽，不写明文，不出现在 `Outputs` 或描述中。
- 可选属性按需填写，不主动补齐默认值；用户显式要求的取值即使等于服务默认值也要显式写入。
- 复用已有集群、端点等资源时，其 ID 经 String 参数传入；参数的 `AssociationProperty` 等关联元数据仅在用户明确要求时按其指定的字段和值填写（常用标识见[集群专题](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)）。

## 字段核对与失败判断

- 字段核对逐级下降、命中即停：① 本页与对应专题；② 该资源类型的官方 ROS 资源页（各专题附链接）；③ ROS `GetResourceType` 元数据或环境提供的 IaC 技能 schema 查询。需要精确枚举、必填性、默认值、可更新性或未覆盖字段时至少核对到 ②；各级查不到或渠道不可用时如实说明缺口，不臆测取值，不凭字段名或 API/SDK 参数推断 ROS 属性。
- 元数据/文档工具的临时性失败（DNS 解析失败、连接超时、服务暂不可用）不代表资源或接口不存在：如实报告临时失败，降级到已验证的离线知识并标注未确认项；拼写、枚举、必填缺失等确定性错误回官方 Schema 核对后修正模板，不靠重试解决。
- 引擎与版本可用性、规格售卖、可用区库存、网络连通性、账号权限生效与部署结果由部署方在云端核对，本知识库只覆盖模板写法与离线判断。
