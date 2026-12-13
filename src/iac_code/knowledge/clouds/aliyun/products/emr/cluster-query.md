# 查询已有 EMR 集群（DATASOURCE::EMR::Cluster2）

返回入口：[EMR 产品入口](knowledge://clouds/aliyun/products/emr/emr.md)

适用：集群已经存在，模板只需要按条件筛选并引用其信息。`DATASOURCE::EMR::Cluster2` 是只读数据源，不创建、不修改集群，也不能替代 `ALIYUN::EMR::Cluster` 完成栈内创建或配置迁移。

## 过滤条件与依赖

`Properties` 下的条件均为可选，按查询意图填写，不主动补齐：

- `ClusterIds`：按集群 ID 列表过滤。
- `ClusterName`：按集群名称过滤；目标集群改名后需确认该条件是否仍匹配。
- `ClusterStates`、`ClusterType`、`PaymentTypes`：分别按状态、类型、付费方式列表过滤；枚举以官方定义为准。
- `ResourceGroupId`、`Tags`：按资源组或标签过滤，`Tags` 最多 5 项。
- `RefreshOptions`：控制栈更新时数据源刷新策略，官方允许 `Always`、`Never`；`Never` 表示不刷新数据源，`Always` 的完整语义与默认值查官方文档。

常见关系是先用 `ALIYUN::EMR::Cluster` 创建集群，再把其 `ClusterId` 放入本资源 `Properties.ClusterIds` 的列表中，形成创建后查询的隐式依赖。也可以仅按 `ClusterName` 等条件查询既有集群，此时不依赖创建资源。

## 可引用输出

- `ClusterIds`：查询到的集群 ID 列表。
- `Clusters`：集群详情列表；具体子字段未在摘录中展开，引用前查官方 schema。

## 易错边界

- `ClusterIds` 既是输入过滤条件 `Properties.ClusterIds`，也是输出属性 `Fn::GetAtt` 的 `ClusterIds`；前者是查询条件，后者是查询结果，路径与语义不同。
- `ALIYUN::EMR::Cluster` 输出单数 `ClusterId`；本数据源输出复数 `ClusterIds` 和 `Clusters`，没有单数 `ClusterId`。取创建资源结果时指向创建资源，取查询结果时指向数据源。
- 本资源的 `ClusterType` 是列表过滤条件，创建资源的 `ClusterType` 是单值字符串；计费过滤字段为 `PaymentTypes`，不是创建资源的 `ChargeType`。
- 只读查询不能解决不可更新字段变更；存量集群配置更新规则见[迁移与更新 EMR 集群配置](knowledge://clouds/aliyun/products/emr/cluster-update.md)。

## 官方资料

- [DATASOURCE::EMR::Cluster2 过滤属性、约束与输出](https://help.aliyun.com/zh/ros/developer-reference/paidlc-2)
- [ALIYUN::EMR::Cluster 输出属性](https://help.aliyun.com/zh/ros/developer-reference/aliyun-emr-cluster#concept-xsc-jmm-4fb)
