# 存量 TSDB 实例配置变更与迁移核对

本文面向由栈管理的既有 `ALIYUN::TSDB::HiTSDBInstance`（尤其承载生产数据的实例），说明调整配置前如何按官方“允许更新”标记把原地调整与迁移分流，以及更新原栈前必须完成的核对。返回 [时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。新建实例的停售分流、规格容量、网络绑定与付费时长排查见[TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。

## 何时采用

- 运维要在既有实例上改别名、调白名单、换可用区/专有网络/交换机、扩存储或改规格，并打算直接改模板更新原栈时，先用本文分流，不要一律“只改模板后更新原栈”。
- 实例由当前栈声明并管理时，才谈得上通过更新原栈调整其配置；复用外部既有实例（ID 由调用方传入、未在本栈声明）时，本栈更新不管理其配置，变更要在实例的实际管理方执行，路径另查产品文档。
- 只在既有实例上建库或建账号不需要改实例配置，见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)与[管理 TSDB for InfluxDB 用户](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)。
- 既有实例承载生产数据时，不可更新字段的变更可能牵涉实例替换与数据处置；未确认官方语义、数据迁移与回退安排前不执行栈更新。

## 按允许更新标记逐项分流

[官方资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)逐项标注“允许更新”，据此对每类变更意图判定：

- 改实例别名（`InstanceAlias`）：允许更新，可原地更新原栈，不需要重建实例或迁移数据。别名只便于人工识别，不能替代 `InstanceId` 参与依赖引用；不要把改别名当作网络或位置迁移。
- 改白名单（`SecurityIpList`）：允许更新，可原地更新原栈。这是访问控制变更，以最终白名单列表整体表达目标访问范围（List，ROS 参数用 Json）；收紧前盘点写入采集、查询看板、报表与告警任务的来源 IP/CIDR，保留业务所需网段，避免把合法访问方锁出，也避免误放开。变更后验证读写连通。官方文档未说明生效时间、对存量连接的影响与中断风险，不假定立即生效或无中断；回退需再次变更白名单并验证，不假定改回模板即自动恢复。
- 改交换机（`VSwitchId`）、专有网络（`VPCId`）或可用区（`ZoneId`）：均不可更新，不是原地迁移网络或部署位置，按下文迁移核对处理。
- 扩存储（`InstanceStorage`）、改规格（`InstanceClass`）：均不可更新，不是原地扩容；目标容量仍受按规格的容量边界约束，见[TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。
- 改磁盘类型（`DiskCategory`）：不可更新，同样按迁移核对处理。
- 改付费与时长（`PayType`、`PricingCycle`、`Duration`）：均不可更新，判定与处置沿用[TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)的付费与时长排查结论，再按本文迁移核对处理。
- 官方属性表中仅 `InstanceAlias` 与 `SecurityIpList` 标“是”，其余已列字段均标“否”；本文未覆盖的字段或后续新增约束不据本文推断可更新，以当前官方资源页与 `GetResourceType` 为准。

“允许更新”只说明该字段能否原地更新，不说明更新失败或遇到不可更新字段时 ROS 的替换行为；产品侧是否另有控制台或 API 的扩容、迁移路径，ROS 资源页未说明，另查产品文档与控制台，不在模板层面推断。资源栈层面的更改集预览、替换更新语义与资源栈策略保护见[更新原栈前预览变更并保护存量实例](knowledge://clouds/aliyun/products/tsdb/stack-update-preview-and-protection.md)。

## 原地更新项的操作要点

- `InstanceAlias`、`SecurityIpList` 在官方属性表中均标记为可选属性，创建时未写入也可后续补齐或调整；只改这两项不涉及新建实例，不按新建路径重新核对停售与可创建安排，但仍属于对生产实例的变更，需安排变更窗口与验证。
- 白名单元素可为单 IP 或 CIDR 网段，取值语义与常见示例见[TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)；开放范围按实际访问来源最小化，不要为“先通再收”长期放开全网。
- 官方文档未说明这两项更新的生效时间、是否影响既有连接与失败回滚方式，这些保持待查；回退按记录变更前取值、逐项验证的方式自行设计。
- 受资源栈策略保护的实例，别名与白名单的原地更新同样会被拒绝；按[变更预览与存量保护](knowledge://clouds/aliyun/products/tsdb/stack-update-preview-and-protection.md)临时放开本次目标资源后再更新。
- 把可原地更新项与不可更新项分开提交，不要将别名、白名单调整混进一次网络或规格变更，避免小改动被卷入迁移。
- “模板里只改了别名/白名单”不等于“本次更新只涉及这两项”：模板声明的是实例的完整目标状态，更新原栈按模板当前内容提交其余属性。提交前逐项比对模板与实例实际配置，重点是 `ZoneId`、`VPCId`、`VSwitchId`、`InstanceClass`、`InstanceStorage`、`DiskCategory` 与付费三项；发现差异先把模板对齐到实例现状，或按本文迁移核对另行处理，不要在别名/白名单更新中顺带提交不可更新字段的差异。ROS 对这类差异的实际行为仍按上文替换语义核对，不假定一定被拒绝或一定替换。提交前用更改集预览本次更新，确认实例资源的变更不含删除或替换后再执行。
- 同一次更新中不要顺带移除实例声明、切换其创建条件或改动删除/保留等生命周期设置；这些改动对存量实例与数据的处置语义，先按[更新原栈前预览变更并保护存量实例](knowledge://clouds/aliyun/products/tsdb/stack-update-preview-and-protection.md)核对替换与删除语义（从模板中移除资源属于 `Update:Delete`），未确认前不提交，不假定实例与数据一定保留。条件化创建与依赖见[组织 TSDB 实例、数据库与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)。

## 更新原栈前的迁移核对

对不可更新变更，逐项完成以下核对，未确认前不执行栈更新：

1. 替换与旧实例、数据处置语义：核对当前[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)与 `GetResourceType` 的更新标记，再按[如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)核对替换语义——删除资源后重新创建、物理 ID 变化、控制台需显式开启；用更改集预览本次提交对该实例的实际动作，确认 ROS 是替换、拒绝还是其他行为，以及旧实例会被删除、保留、释放还是与新实例并存、其中数据如何处置。属性表标“否”不证明替换一定发生，也不证明旧实例或数据自动保留、迁移或删除；官方替换更新文档未说明数据处置，保持待查。
2. 停售与可创建复核：若按替换处理，等同再新建一个实例，仍受停售提示与目标账号、地域可创建安排约束；按[TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)的停售分流重新核对最新[停售通知](https://help.aliyun.com/zh/document_detail/432278.html)与实际售卖信息，不假定当前仍可重建。未确认可新建前不把替换当作可行路径。
3. 数据迁移与回退安排：确认业务数据的迁移路径与工具，查产品数据迁移、备份文档或控制台核实，本文不假定具体方式；规划迁移窗口、迁移期间的增量写入处理、新实例验证、应用连接切换顺序、回退触发条件与验证标准。保留旧实例与数据直至新实例验证通过，不在同一次变更中清理旧实例，也不把回退寄托在“改回模板即自动恢复”——把不可更新字段改回原值同样不是原地路径。
4. 下游引用与消费方：盘点栈内引用（`ALIYUN::TSDB::InfluxDBDatabase`、`ALIYUN::TSDB::InfluxDBUser` 的 `InstanceId`，输出中的 `InstanceId`、`ConnectionString`、`PublicConnectionString`、`ReverseVpcIp`、`ReverseVpcPort`）与栈外消费方（连接串、采集任务、看板、告警、脚本）；若替换后实例 ID 或连接地址变化，逐项规划切换与验证。只检查栈内引用不足以证明没有外部消费方。ROS 会自动更新引用了被更新资源的其他资源，替换实例时把建库、建账号资源一并纳入切换与验证计划。替换得到的是新实例，先确认其 `EngineType` 仍为 TSDB for InfluxDB，再重建库与账号资源。复用与依赖见[组织 TSDB 实例、数据库与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)。
5. 目标网络与位置合法性：换 VPC、交换机或可用区时，确认目标交换机属于目标 VPC、可用区与实际部署匹配、资源属于目标账号与地域；目标位置能否提供目标规格、容量与磁盘类型，按当前售卖信息与官方资源定义核对，不假定原配置在目标位置同样可售；新实例的白名单按目标访问来源重新配置，连接地址与客户端连通性重新验证。
6. 执行条件：以上核对完成、数据迁移与回退安排确认后才更新原栈；实例受资源栈策略保护时，按官方临时覆盖策略只放开本次目标资源，不放开全栈。任一关键项未确认时保持待查，核对缺口不是跳过核对或先行更新的理由。

迁移路径：按核对结论另行创建目标配置的新实例，或采用官方确认的替代路径；完成数据迁移与消费方切换后再处置旧实例。不要把“直接改模板更新原栈”当作网络、位置、规格或存储的迁移手段。

## 易错边界

- 把改 `VSwitchId`、`VPCId`、`ZoneId` 当作原地迁移，或把扩 `InstanceStorage` 当作原地扩容，都会误走更新原栈路径。
- 不知道 `InstanceAlias`、`SecurityIpList` 可原地更新而误走重建或迁移流程，同样不必要；重建反而引入停售约束与数据风险。
- 用别名替代 `InstanceId` 参与依赖，或以为改白名单能改变网络与部署位置，均不成立。
- 假定替换必然发生、必然保留数据，或假定停售下当前仍可重建；核对缺口不是跳过核对或执行栈更新的理由。
- 把必填项齐全、模板能解析当作变更可行：解析成功不证明可新建、可替换或数据可保留。
- 停售不推断存量已停服；存量维护按最新通知与实例实际状态决定，见[TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。
- 本页不验证规格库存、账号权限、部署可行性、数据迁移能力或运行时连通性。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
- [【通知】TSDB实例停止售卖说明](https://help.aliyun.com/zh/document_detail/432278.html)
- [时序数据库 TSDB 产品概述](https://help.aliyun.com/zh/document_detail/54825.html)：数据迁移工具与兼容性的查询入口，具体结论以官方当前文档为准。
- [如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)
- [ROS 产品文档入口](https://help.aliyun.com/zh/ros/)：更新栈与替换语义的补充查询入口，具体结论以官方当前文档为准。
