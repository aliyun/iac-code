# 集群配置迁移与数据保护（ALIYUN::ElasticSearch::Instance）

适用于已承载业务数据的 Elasticsearch 集群：通过 ROS 栈更新调整配置，或删除/释放栈内实例；新建空实例同样适用此分类，只是数据风险较低。产品入口、选型与 schema 查证顺序见 [阿里云 Elasticsearch](knowledge://clouds/aliyun/products/elasticsearch/elasticsearch.md)；节点、网络与计费属性本身的含义见 [集群规格、网络与访问配置](knowledge://clouds/aliyun/products/elasticsearch/instance-spec-and-network.md)。

## 先分清更新语义

[官方 Instance 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance)对每个属性标注「允许更新」。标「是」的属性可在栈更新中原地调整；标「否」的属性不能原地生效，改动要按实例重建、数据丢失和下游连接变化来评估。

### 允许更新（可原地调整）

`DataNode`、`MasterNode`、`Password`、`EnablePublic`、`PublicWhitelist`、`PrivateWhitelist`、`KibanaWhitelist`、`ResourceGroupId`、`Description`、`Tags`。

「允许更新」只说明 ROS 不会因此替换实例，不代表变更过程没有影响：官方 FAQ 明确升配或降配规格会触发蓝绿变更，节点 IP 地址变化、数据从旧节点迁移到新节点，不能指望「原地升配 CPU 而不动数据」。节点类变更（`DataNode`、`MasterNode`）建议低峰期执行，变更前后确认集群状态与业务读写正常，具体影响以官方产品文档与控制台变更提示为准（[实例 FAQ](https://help.aliyun.com/zh/es/support/faq-about-alibaba-cloud-elasticsearch-clusters)）。

### 不允许更新（改动即重建风险）

`Version`、`VSwitchId`、`InstanceChargeType`、`Period`、`PeriodUnit`、`DeleteType`、`EnableKibanaPublic`、`EnableKibanaPrivate`、`KibanaNode`、`YMLConfig`、`ZoneCount`、`ZoneId`、`InstanceCategory`。

- `Version`：换内核版本不能靠栈更新完成，要走产品侧路径，且并非只有重建一条路。控制台版本升级仅支持部分路径（如 5.5.3→5.6.16、5.6.16→6.3.2、6.3.2→6.7.0，8.x 升级到该大版本下的最新版本；7.x 不支持升级到其他版本，含 8.x），升级前须通过升级检查（配置兼容性、集群 Green 状态、最近 1 小时内完成快照备份），升级会触发集群重启（蓝绿变更或原地变更），期间 Kibana 不可用，建议低峰执行并先在测试实例验证。不支持的升级路径或降级需求，先购买目标版本实例并迁移数据、验证后再退订/释放原实例；注意 OSS 快照不支持从高版本向低版本恢复。完整路径与步骤见 [升级实例版本与更新内核补丁](https://help.aliyun.com/zh/es/user-guide/upgrade-the-version-of-a-cluster)、[实例 FAQ](https://help.aliyun.com/zh/es/support/faq-about-alibaba-cloud-elasticsearch-clusters)。
- `VSwitchId`：换交换机意味着换网络位置与新实例，连接地址、白名单和下游配置都要跟着改。
- `InstanceChargeType`、`Period`、`PeriodUnit`：付费类型与购买时长不能经这些属性原地转换。
- `DeleteType`：释放类型在创建时确定，事后不能经栈更新修改；实际释放行为按实例当前生效的释放类型执行。
- `EnableKibanaPublic`/`EnableKibanaPrivate`/`KibanaNode`：Kibana 访问形态与节点不可原地改，而实例公网开关 `EnablePublic` 可以，两者不要混为一谈。

修改不允许更新的属性时，按 ROS 替换语义评估实例重建：先完成快照/备份或数据迁移并验证可恢复，再提交栈更新，不得当作普通参数改动。产品提供迁移、容灾、备份方案（见 [产品概述](https://help.aliyun.com/zh/es/product-overview/what-is-alibaba-cloud-elasticsearch)）。

### 父属性「是」不等于全部子字段可原地更新

官方子字段表逐项标注，改到不可更新子字段同样按重建与数据丢失风险评估：

- `DataNode`：`Amount`、`DiskSize`、`Spec`、`DiskType` 允许更新；`DiskEncryption`、`PerformanceLevel` 不允许更新。
- `MasterNode`：仅 `Amount` 允许更新；`Spec`、`DiskSize`、`DiskType` 不允许更新。
- `Tags` 父属性标「是」，其子字段逐项标注以官方文档为准。

子字段完整标注见 [官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance)。以上清单依据官方文档当前标注，可能随产品演进变化，重大变更前可用官方文档或 `GetResourceType` 复核。

## 提交前用更改集确认是否替换实例

属性标注只是分类依据，本次更新到底会不会替换实例，用 ROS 更改集在生效前预览：更改集可预览更新操作对资源栈的影响、是否删除或替换关键资源，只有执行更改集后更新才真正生效（[什么是更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)、[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。

- 用改好的模板对已有栈创建 `UPDATE` 类型更改集，查看更改记录或 `GetChangeSet` 返回的 `Changes[].ResourceChange`：`LogicalResourceId` 定位实例，`Action` 是变更动作，`Replacement` 指示是否替换（官方示例为 `Action: Modify`、`Replacement: False`）。字段完整取值见官方数据结构说明（[查看更改集](https://help.aliyun.com/zh/ros/user-guide/view-a-change-set)）。
- 预览显示实例被替换或删除时先停止执行，回到备份/迁移决策；确认只是原地修改后再执行更改集。
- 更改集只反映 ROS 侧动作，不验证业务数据能否恢复，备份与恢复验证不能省。

## 释放类型与数据清除时点

官方文档对 `DeleteType`（AllowedValues：`immediate`、`protective`）的说明对照（[DeleteType 属性说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance#concept-xsc-jmm-4fb)）：

| 取值 | 数据清除时点 | 恢复窗口 |
| --- | --- | --- |
| `protective`（默认） | 实例被冻结 24 小时后，数据才会被完全清除 | 冻结期间实例仍显示在实例列表中，可选择「恢复实例」或「立即释放」 |
| `immediate` | 集群释放后立即删除，存储的数据随之删除 | 无恢复窗口；系统同时把该集群从 LogStash 集群列表中移除 |

选择与操作判断：

- 承载业务数据、需要误删兜底：用 `protective`（默认值，也可显式写入以表明保护意图）。该属性不允许更新，创建后再想加保护无法经栈更新实现，保护取值务必在创建时确认。
- 只有确认数据已备份/迁移、无需保留且要求立即回收资源时，才用 `immediate`。
- `protective` 不是备份：24 小时后数据仍会完全清除，长期保留必须依赖快照/备份或数据迁移。
- 「把已有实例从 `immediate` 改成 `protective`」不能靠改栈模板实现。删栈前在实例列表核对该实例当前生效的释放类型；与预期不符时，先按官方实例管理文档确认可行的调整方式，再执行删栈。
- 误删补救：`protective` 冻结期内在实例列表执行「恢复实例」；选择「立即释放」会提前结束保护。

## 变更前后的核对步骤

变更前：

1. 取当前栈模板与实例实际配置，逐项比对差异，把差异分成允许更新、不允许更新两类（子字段逐项核对）。
2. 出现不允许更新项时，先决定是接受实例重建，还是改走产品侧运维/迁移路径，不要当普通参数改动提交。
3. 落实快照备份或数据迁移，并验证可恢复；记录数据量与恢复耗时是否满足业务窗口。
4. 记录 `InstanceId`、`Domain`/`PublicDomain`、`Port`、`KibanaDomain` 等被下游引用的返回值，重建后这些值会变化。
5. 用更改集预览本次更新，确认实例没有被替换或删除；有替换先回到第 2、3 步。
6. 确认实例当前生效的 `DeleteType`、模板中的 `DeletionPolicy` 与本次删栈/回滚计划一致。

变更后：

1. 核对栈事件、实例 `Status` 与 `InstanceId` 是否变化，确认没有发生意料之外的实例替换；出现非预期替换，立即按备份/恢复方案处置。
2. 核对节点规格与数量、白名单、公网开关、资源组是否按预期生效。
3. 用业务侧读写与 Kibana 连通性验证，而不只看栈状态成功；修改过 `Password` 时同步更新客户端凭据并验证登录与读写。
4. 若确实发生重建，更新下游连接地址、白名单与监控，核对新实例数据完整性与业务切换后，再清理旧实例，并确认旧实例的数据处置符合预期。

释放/删栈前：确认备份/迁移已验证；确认模板 `DeletionPolicy` 与实例当前生效的 `DeleteType`；官方 `immediate` 说明提及会从 LogStash 集群列表移除，存在 Logstash 等上下游引用时先核对；确认栈内其他资源引用该实例输出的部分不会因删除而失败或误删。`protective` 下若需彻底回收再执行「立即释放」；若属误删，在 24 小时冻结窗口内执行「恢复实例」，删除后也应在冻结窗口内复核是否需要恢复。

## 既有资源保护：先控制是否释放，再控制数据清除

两层控制不要混淆：`DeletionPolicy` 决定 ROS 删栈或移除资源时是否释放实例，`DeleteType` 决定实例被释放后数据何时清除、有无恢复窗口。

- `DeletionPolicy: Retain` 表示从栈移除资源或删栈时保留实例本身；`Delete` 会连同实例一起删除，未设置删除策略时按 `Delete` 处理。承载业务数据的实例建议在模板里显式写 `Retain`（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。
- 调用 `DeleteStack` 时，`RetainResources` 只决定按 `Delete` 处理（显式 `Delete` 或未设置）的资源是否保留；`DeletionPolicy=Retain` 的资源无论是否列入都会保留（[DeleteStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-deletestack)）。临时兜底可列入 `RetainResources`，长期保护写进模板。
- 只想把实例移出栈生命周期、继续保留数据：先更新栈把该资源的 `DeletionPolicy` 改为 `Retain`（未设置或为 `Delete` 时必须先做这一步），再从模板 `Resources` 与 `Outputs` 中删除该资源及其引用并更新栈；顺序颠倒会直接释放实例。
- 完全不希望栈操作影响已有实例时，从一开始就不纳管，用参数传入其连接信息；纳管与否在模板设计阶段决定，而不是删栈时补救。
- `Retain` 只是不释放，不是备份；`DeleteType` 不在 `Fn::GetAtt` 返回值清单中，当前取值从模板属性或控制台确认，不要试图从栈输出读取。
