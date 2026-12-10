# 云原生数据库 PolarDB

PolarDB 是阿里巴巴自研的云原生数据库，采用计算存储分离架构，提供弹性伸缩、高性能、海量存储的数据库服务；100% 兼容 MySQL 和 PostgreSQL 生态，高度兼容 Oracle 语法（[产品指南](https://help.aliyun.com/zh/polardb/)）。本页是 ROS 模板编写的产品入口；未覆盖的字段、引擎/版本差异与条件必填项以对应资源的官方 ROS Schema 为准，不凭字段名或 API/SDK 参数推断 ROS 层级。

## 核心选型

- **新建还是复用集群**：需要新集群时用 `ALIYUN::POLARDB::DBCluster`，引擎、版本、规格、网络与白名单写入其属性；复用已有集群时以参数传入集群 ID，或用 `DATASOURCE::POLARDB::DBClusters` 按条件查询选定，不重复创建集群，也不重复声明其既有配置。判断与写法见[新建或复用集群](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- **网络归属**：集群部署在指定 VPC 与交换机内；本页所列 PolarDB 资源不自行创建 VPC，网络须由已有资源或参数提供（[VPC 与交换机](knowledge://clouds/aliyun/products/vpc/vpc.md)）。
- **访问链路**：网络（VPC/交换机）→ IP 白名单 → 账号与数据库权限 → 连接地址，缺一环都连不上；公网地址本身不授予数据库访问权限。仅内网访问的场景不分配公网地址即可，这是场景选择而非产品全局限制。
- **最小权限与口令保护**：账号权限按业务需要选择，普通授权场景不依赖默认高权限；账号与 AI 功能账号的口令经 `NoEcho: true` 的参数传入，不写入 `Outputs`。见[账号、数据库与授权](knowledge://clouds/aliyun/products/polardb/accounts-and-databases.md)。

## 资源用途与依赖

- `ALIYUN::POLARDB::DBCluster`：新建集群的根资源，依赖已有 VPC 与交换机（两者须同属一个 VPC）；引擎、版本、节点规格与付费方式决定能力与成本，版本必须写成字符串，规格库存由部署方核对。详见[新建或复用集群](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- `DATASOURCE::POLARDB::DBClusters`：按引擎、版本、资源组等条件只读查询已有集群，不创建或修改任何资源；输出集群 ID 列表与详情列表，适合目标集群由部署环境决定、模板只负责挑选的场景。详见[新建或复用集群](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- `ALIYUN::POLARDB::Account`：在集群内创建数据库账号，经 `Properties.DBClusterId` 归属集群（同栈资源或已有集群 ID 参数均可）；权限类型影响授权范围，无 `Fn::GetAtt` 返回属性。详见[账号、数据库与授权](knowledge://clouds/aliyun/products/polardb/accounts-and-databases.md)。
- `ALIYUN::POLARDB::Database`：在集群内创建数据库，可同时为普通账号授权（授权是该资源的属性，不是独立资源）；同栈授权须用 `DependsOn` 等待账号创建完成，无 `Fn::GetAtt` 返回属性。详见[账号、数据库与授权](knowledge://clouds/aliyun/products/polardb/accounts-and-databases.md)。
- `ALIYUN::POLARDB::DBClusterEndpoint`：在集群上创建自定义端点（如内网只读端点），经 `DBClusterId` 归属集群；读写模式与是否自动纳入新增节点影响读流量分配，端点标识与连接地址是两个不同的返回属性。详见[端点与连接地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-addresses.md)。
- `ALIYUN::POLARDB::DBClusterEndpointAddress`：为指定端点申请公网地址或变更已有私网地址，同时依赖 `DBClusterId` 与 `DBEndpointId`；`NetType` 取值决定公网/私网语义，纯内网访问场景不需要。详见[端点与连接地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-addresses.md)。
- `ALIYUN::POLARDB::AITask`：在已有或同栈集群上开通 PolarDB for AI 功能，必填集群 ID 与用于开通该功能的数据库账号、口令；节点类型区分 AI 节点与搜索 AI 节点，不创建集群、账号或网络。详见[开通 PolarDB for AI](knowledge://clouds/aliyun/products/polardb/polardb-ai.md)。

## 字段核对与临时故障

- 本页与专题未覆盖的字段、引擎/版本差异、不确定的枚举或嵌套结构，生成前查询官方 ROS Schema（`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::POLARDB::<资源>"})`）或专题内链接的官方资源文档；资源类型名、属性名与层级以官方 Schema 为准。
- `GetResourceType` 元数据临时不可用、文档搜索 DNS 解析失败属临时故障：短暂等待后重试同一调用一次，仍失败则如实报告，不把该 API 当作不受支持，也不据失败推断字段约束。

## 相关公共页面

- ROS 模板结构与校验流程：knowledge://clouds/aliyun/products/ros/ros-template.md
- 参数规范（AssociationProperty、NoEcho、联动过滤）：knowledge://clouds/aliyun/products/ros/template-parameters.md
- ROS 资源查询与错误处理：knowledge://clouds/aliyun/products/ros/ros.md
- VPC 与交换机产品页：knowledge://clouds/aliyun/products/vpc/vpc.md
- 产品索引：knowledge://clouds/aliyun/products/index.md
