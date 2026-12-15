# DashVector 集群故障排查与生命周期处置

本页给 `ALIYUN::DashVector::Cluster` 的逐步查法与处置顺序。分诊结论、试用期限与数量、到期删数据、不可更新与换新连接标识风险以主入口[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)为准，本页不重述；模板报错见[集群规格与模板核对](knowledge://clouds/aliyun/products/dashvector/cluster-template-checks.md)。

## 何时读本页

- 入口分诊不足，需确认实例存续、创建时间或消失来源。
- 需到期前升配保留数据，或到期后重建迁移。
- 实例仍在，需细查 Collection、API Key、网络。

## 查实例存续与消失来源

1. 用既有栈输出/部署记录的 `InstanceId` 查控制台集群列表；ROS 集群同时查栈状态与资源事件，栈创建完成不代表实例仍在。
2. 实例不在：查集群详情、创建记录或栈事件，确认形态（试用/付费）、创建时间与删除/替换来源，再套主入口到期口径，不凭空按到期解释。
3. 实例仍在：转运行时核对。

## 升配与重建迁移

- 接近到期且仍在：按主入口「不可更新与免费试用」走产品侧升配付费（[创建 Cluster](https://help.aliyun.com/zh/document_detail/2631966.html)），不在 ROS 内原地改规格；变更后核对实际形态与栈声明，避免漂移。
- 已到期释放：新建集群并重新导入向量，规格/副本按主入口选型（[实例规格](https://help.aliyun.com/zh/document_detail/2636861.html)）。
- 顺序：新建集群 → 重建 Collection 并写入 → 确认写入完成 → 客户端与下游切新 `Endpoint`、`InstanceId`（ROS 经 `Fn::GetAtt`）。未确认写入或沿用旧标识的风险见主入口「不可更新与免费试用」。

## 运行时核对

- `Endpoint` 与 API Key 是否对应当前集群（重建后易沿用旧值）、网络可达。
- 目标 Collection 是否存在、数据是否写入成功；数量上限见主入口「不可更新与免费试用」。
- Collection、API Key 不在 ROS 资源范围，按官方产品文档排查，不用集群属性修复。
