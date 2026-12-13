# 阿里云 E-MapReduce（EMR）产品入口

E-MapReduce（EMR）是阿里云上的开源大数据平台，用于构建大数据处理系统解决方案。本入口覆盖已核对的 `ALIYUN::EMR::Cluster` 与 `DATASOURCE::EMR::Cluster2`；具体属性结构、完整枚举和线上行为以官方资源定义为准。

## 资源选型

- 需要由 ROS 栈创建并管理旧版 EMR 集群，且业务使用 `HADOOP`、`KAFKA`、`DRUID`、`ZOOKEEPER`、`DATA_SCIENCE`、`GATEWAY` 等早期集群类型时，选择 `ALIYUN::EMR::Cluster`。官方说明该资源基于旧版 EMR API；若没有早期集群类型需求，应核对新版 API 的 [`ALIYUN::EMR::Cluster2`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster2) 创建资源。该创建资源与本文的只读数据源 `DATASOURCE::EMR::Cluster2` 不是同一类型，不能混用。创建必填、依赖与输出见[创建 EMR 集群](knowledge://clouds/aliyun/products/emr/cluster-creation.md)。
- 集群已经存在，模板只需要按 ID、名称、状态、类型、付费方式、资源组或标签检索并引用结果时，选择 `DATASOURCE::EMR::Cluster2`。它不创建、不修改集群，不能替代栈内创建资源。过滤条件、输出和引用差异见[查询已有 EMR 集群](knowledge://clouds/aliyun/products/emr/cluster-query.md)。
- 两者可在同栈协作：`ALIYUN::EMR::Cluster` 输出 `ClusterId` 后，数据源可用 `ClusterIds` 过滤列表接收该输出并形成隐式依赖；也可仅按 `ClusterName` 等条件查询既有集群。`ClusterType=GATEWAY` 时，创建资源通过 `RelatedClusterId` 关联主集群 ID。
- 修改包含 `ALIYUN::EMR::Cluster` 的存量模板时，先固定用户提供的原始模板和明确请求，再查官方属性表的“允许更新”列，最后判断引用波及。已核对官方属性表条目中仅 `Name` 允许更新，机器组、网络、自定义配置等摘录覆盖字段不允许更新。查证顺序、最小变更、保留规则和引用波及见[迁移与更新 EMR 集群配置（最小变更与保留规则）](knowledge://clouds/aliyun/products/emr/cluster-update.md)。

## 入口级关键判断

- 新建集群时按创建专题核对必填属性、条件必填与输出；只填写用户要求、必填或条件必填的属性，不主动补可选默认值，用户明确要求显式写入等于默认值的属性时仍应落实。
- 创建资源与数据源的可用输出不同。引用前先核对资源类型、`Fn::GetAtt` 属性名和单复数，不要把创建资源、只读查询或输入过滤混用。
- 存量模板仅请求修改 `Name` 这类允许更新属性时，只改用户明确请求且官方允许更新的目标属性或其明确指定的绑定；不可更新字段和未涉及的资源、参数、输出、条件、依赖、顺序与元数据逐项保持原样，不要把创建资源改成只读数据源或新增未请求内容。按名称过滤、含名称输出需单独核对；按集群 ID 的引用不应仅因名称变化而自动改写。

## 官方资料

- [ALIYUN::EMR::Cluster 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster#concept-xsc-jmm-4fb)
- [`ALIYUN::EMR::Cluster2` 新版集群创建资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster2)
- [DATASOURCE::EMR::Cluster2 资源定义](https://help.aliyun.com/zh/ros/developer-reference/paidlc-2)
- [E-MapReduce 产品概述](https://help.aliyun.com/zh/emr/)
