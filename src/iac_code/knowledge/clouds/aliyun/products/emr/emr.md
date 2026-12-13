# 阿里云 E-MapReduce（EMR）产品入口

阿里云 E-MapReduce（Elastic MapReduce）是运行在阿里云上的开源大数据处理平台，用于创建和管理承载开源大数据组件的集群。ROS 模板通过 `ALIYUN::EMR::Cluster` 创建集群，通过 `DATASOURCE::EMR::Cluster2` 只读查询已有集群；两者职责不同，不能互相替代。产品定位见 [E-MapReduce 产品指南](https://help.aliyun.com/zh/emr/)。

## 核心选型与依赖

- 需要由当前栈创建并管理新的 EMR 集群、调整集群版本或节点组拓扑，或让后续资源引用新集群 ID 时，使用 `ALIYUN::EMR::Cluster`；创建成功后可通过 `Fn::GetAtt` 获取 `ClusterId` 等输出。
- 只需要按名称、ID、状态、类型、付费方式、资源组或标签检索已有集群时，使用 `DATASOURCE::EMR::Cluster2`。该资源不创建、不修改集群，过滤属性全部可选；已有集群满足需求时不要为了查询而先建集群。
- `GATEWAY` 集群属于创建侧特例，必须先确定主集群并通过 `RelatedClusterId` 建立关联；数据源查询不能替代这种关联。
- VPC、交换机、安全组、主集群和外部元数据库可以复用已有资源，也可以在同栈先创建再引用。EMR 集群属性接收 `VpcId`、`VSwitchId`、`SecurityGroupId` 等 ID；本资源不提供创建 VPC 或交换机的属性，未指定安全组 ID 时可按 `SecurityGroupName` 创建安全组。
- 同一栈可以先创建集群，再把创建资源的 `ClusterId` 作为数据源 `ClusterIds` 过滤条件；如果只需要新集群 ID，直接引用创建资源输出即可，不必额外添加数据源。

## 关键约束与边界

- `ALIYUN::EMR::Cluster` 有 8 个基础必填属性：`ChargeType`、`ClusterType`、`EmrVer`、`HostGroup`、`Name`、`NetType`、`UseLocalMetaDb`、`ZoneId`；包年包月、VPC 网络、`GATEWAY`、用户 RDS 元数据和高可用会引入条件必要输入。
- 输出单复数不同：创建资源输出单数 `ClusterId` 等；数据源输出列表 `ClusterIds` 与详情列表 `Clusters`，没有单数 `ClusterId`。`ClusterIds` 在数据源中既是过滤输入又是输出，路径和语义不能混用。
- `EmrVer` 版本清单、`HostGroup` 列表项结构、`NetType` 与 `ClusterStates` 等枚举未在官方摘录中展开。字段层级、必填性、枚举和输出以 ROS 资源 schema 为准，不得凭 API/SDK 参数名推断 `Properties` 层级；摘录只给出部分取值时按常见示例对待，不作为校验白名单。

## 按操作深入

- 创建集群、选择计费与网络、准备安全组、配置元数据、高可用与访问能力：[创建 E-MapReduce 集群](knowledge://clouds/aliyun/products/emr/create-cluster.md)
- 查询已有集群、组合过滤条件、控制栈更新时的刷新与引用输出：[查询已有 E-MapReduce 集群](knowledge://clouds/aliyun/products/emr/query-cluster.md)

## 官方资料

- [E-MapReduce 产品指南](https://help.aliyun.com/zh/emr/)
- [`ALIYUN::EMR::Cluster` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster#concept-xsc-jmm-4fb)
- [`DATASOURCE::EMR::Cluster2` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/paidlc-2)
