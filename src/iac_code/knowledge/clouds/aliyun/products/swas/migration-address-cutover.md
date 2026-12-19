# 新建实例迁移的地址对照与切流

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

跨地域迁移、降配等需要新建目标轻量应用服务器，且业务仍按源实例公网/内网地址访问时，用本页决定下游引用是否切换、何时切流以及源实例保留多久；把业务改指向另一台已有实例时同样适用。同一台实例原地升配不更换公网/私网 IP，不适用本页流程，见[数据盘与套餐升配](knowledge://clouds/aliyun/products/swas/disk-and-upgrades.md)。本页只覆盖地址对照与下游引用切换这一步；目标地域复核、动源前备份、数据搬迁与源实例处置的总流程见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/swas/config-migration.md)，不在此重复。

## 地址事实与适用边界

- [产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)说明服务器创建后默认配置一个固定公网 IP。「固定」指该 IP 绑定这台实例，不是可随业务搬迁的资产；不承诺原 IP 可随实例迁移或保留转移，实例到期释放后公网 IP 不保留，见[防火墙与网络互通](knowledge://clouds/aliyun/products/swas/firewall-and-network.md)。
- [套餐升配](https://help.aliyun.com/zh/simple-application-server/user-guide/upgrade-a-simple-application-server)公网/私网 IP 不变仅适用于同一台实例原地升配，见[数据盘与套餐升配](knowledge://clouds/aliyun/products/swas/disk-and-upgrades.md)；不能把这一结论或「固定公网 IP」的字面含义推广到新建目标。新建目标实例使用自己的公网/内网地址，不继承源实例 IP。
- 地址对照的依据是两侧实例的实际回读值：[DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance) 返回 `PublicIpAddress`（公网 IP）、`InnerIpAddress`（内网 IP）与 `NetworkAttributes`（网络返回信息）；`NetworkAttributes` 的具体结构以资源定义为准，不据字段名推断未列出的网络子字段。
- 数据源只读：改绑 `InstanceId` 或调整 `RefreshOptions`（含设为 `Always`）只改变栈读到哪台实例、是否重新查询，不搬迁地址，也不是迁移。跨地域源、目标实例须在各自部署地域的栈中查询；内网互通与 VPC 连接前提见[防火墙与网络互通](knowledge://clouds/aliyun/products/swas/firewall-and-network.md)。

## 回读与对照步骤

1. 确认两侧身份并回读地址。分别用单实例数据源查询源、目标实例，先核对返回的 `InstanceId`、`RegionId` 是预期实例；需要最新值时按[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)设置 `RefreshOptions: Always` 并触发栈更新。不以 `Properties` 已改动、旧输出、`Never` 下的旧结果、升配经验或控制台印象代替回读。
2. 形成源/目标地址对照。逐项记录两侧 `PublicIpAddress`、`InnerIpAddress`、`NetworkAttributes` 的源值与目标值，标明每项是否相同；公网与内网分开记录，不只查公网。
3. 列出受影响下游引用清单。对照两侧地址逐项核对：域名解析记录（指向源公网 IP 的 A 记录）、应用配置/脚本/连接串中硬编码的公网/内网地址、外部合作方与第三方服务 IP 白名单、依赖固定 IP 的监控/安全策略/第三方集成、内部连接串或服务发现、使用源内网 IP 的内部调用方、内网互通与 VPC 连接配置。每项记录引用位置、引用的是源公网还是内网地址、当前指向、应改成的目标值、是否需改与验证结果。
4. 逐项决定切换。仅当某项地址经对照确认一致时，对应引用才可保持不变，但仍须确认实例身份与可达性；地址不同的引用先更新为目标地址（可评估改用域名引用降低后续迁移的地址耦合），再验证目标公网/内网业务路径可达：业务端口连通、目标防火墙已放行所需入方向端口（见[防火墙与网络互通](knowledge://clouds/aliyun/products/swas/firewall-and-network.md)）、业务响应正常，并按可用性核对清单确认 `Status`、`BusinessStatus`、`DdosStatus`、`DisableReason`、`ExpiredTime` 各维度正常（见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)）。内网引用还须满足目标地域互通前提：内网互通仅支持同账号、同地域，跨地域迁移不能沿用源地域的互通关系与 VPC 对等连接，须在目标地域重新评估设置。

## 切换与保留源实例的条件

- 可切流：目标身份与地域正确，地址对照完成，数据与配置复核通过，受影响引用逐项更新并验证目标可达，目标可用性各维度正常。
- 保留源实例作回退兜底：目标未验证、引用未改完、数据未迁完、备份或回滚留存未确认、仍有残留引用指向源地址，或仍需回滚时，不重置、不释放源实例。保留时长受源实例 `ExpiredTime` 与 `ChargeType` 约束，到期、续费与快照清除边界见[备份、快照与系统重置](knowledge://clouds/aliyun/products/swas/backup-and-reset.md)，并存计费与处置时机按[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/swas/config-migration.md)决策顺序第 5 步执行。
- 处置源实例：目标承载业务并验证数据完整、引用切换完成、备份留存与回退窗口确认后，再按独立生命周期操作处置；删除数据源资源不代表源实例已释放。

## 易错边界

- 把「创建后默认配置固定公网 IP」或「升配 IP 不变」推广成「新建迁移 IP 不变」，未对照目标地址就切换解析或释放源实例，会把业务切向不可达地址且失去回退兜底。
- 换绑数据源 `InstanceId` 或 `Always` 刷新只改变栈读到哪台实例，不会更新栈外的 DNS、硬编码地址或白名单；这些引用须按清单逐项另行切换。
- 只对照公网 IP、漏掉内网引用：内部调用方与互通依赖同样以回读地址为准；跨地域后即使两侧 `InnerIpAddress` 取值相同，也分属不同地域的内网环境，不能因取值相同跳过核对。
- 先释放源实例再改引用：释放后公网 IP 不保留，仍指向源地址的引用不可达，且无法回退。
- 地址不同不是查询故障：反复改绑 `InstanceId` 或刷新不会让原 IP 出现在新实例上；先修正下游引用与连通性，再重新查询验证。
- `PublicIpAddress` 可读不代表公网可访问，目标 `Status` 为运行中也不等于可服务；内网引用与公网入口分开判断，不凭单一状态切流。
