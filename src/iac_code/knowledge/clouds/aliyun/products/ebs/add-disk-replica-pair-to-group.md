# 将异步复制对加入一致性复制组

返回[块存储 EBS 产品入口](knowledge://clouds/aliyun/products/ebs/ebs.md)。本专题只说明 `ALIYUN::EBS::DiskReplicaPairAddition` 建立成员关系的条件；复制对本身的创建与查询见[创建与查询云盘异步复制对](knowledge://clouds/aliyun/products/ebs/create-and-query-disk-replica-pair.md)。

## 何时采用

单盘异步复制保护一对主备盘；业务系统跨多块云盘且需要统一管理、确保组内云盘恢复到同一时间点时，可使用一致性复制组。先准备异步复制对，再用本资源建立成员关系。根据[云盘容灾概述](https://help.aliyun.com/zh/ecs/user-guide/overview-8/)，一个组最多添加 17 个异步复制对，复制周期为 15 分钟；组可用于同地域不同可用区或跨地域容灾。

独立复制对支持跨地域，不代表任意站点组合都满足复制组条件。部署前应按最新产品指南核对地域、规格和云盘限制，不从本资源的存在推断目标组已就绪。

## 资源依赖与声明方式

`ALIYUN::EBS::DiskReplicaPairAddition` 只建立成员关系，不创建云盘、复制对或一致性复制组，也不接收 `DiskId`、`Bandwidth`、`RPO` 等复制对创建属性。操作定义见[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapairaddition#concept-08d537b)。

- `Properties.ReplicaPairId` 指定待加入组的复制对。已有复制对可调用 `DescribeDiskReplicaPairs` 查询 ID；同栈复制对使用 `{"Fn::GetAtt": ["<复制对逻辑ID>", "ReplicaPairId"]}`，使复制对先于成员关系就绪。
- `Properties.ReplicaGroupId` 指定目标一致性复制组。模板外已有组由调用方传入 ID；同栈组应按其资源 schema 选择确实返回组 ID 的输出，并保证组先就绪。不能凭本页推断组的资源类型或 `Ref` 返回值。
- 两个属性都是 `Properties` 下直接的 `String`，官方属性表均标为必填。分别绑定组与复制对，不要交叉传值，也不要从复制对资源的 `DiskId` 输出取得复制对 ID。

**更新边界**：官方属性表将 `ReplicaPairId` 标为不允许更新，但未同样明确 `ReplicaGroupId` 的更新行为。需要换组或更换复制对时，应按当前 `GetResourceType` 和资源栈更新策略核对替换影响，不假定两个 ID 都能原地修改。

## 输出与易错边界

本资源仅有 `ReplicaGroupId`、`ReplicaPairId` 两个 `Fn::GetAtt` 输出，分别返回组 ID 和复制对 ID。`ReplicaPairId` 在本资源中既是输入也是输出；在 `ALIYUN::EBS::DiskReplicaPair` 中则只是输出而非输入。

不要把复制对或数据源的 `DiskId`、`CreateTime`、`Bandwidth` 等输出套用到本资源，也不要在需要新建复制对时用本资源替代 `ALIYUN::EBS::DiskReplicaPair`。现有资料未确认本资源的 `Ref` 返回值，需要直接引用资源标识时先查当前 schema。成功声明成员关系也不证明初始同步完成、故障切换可用或运行状态健康。
