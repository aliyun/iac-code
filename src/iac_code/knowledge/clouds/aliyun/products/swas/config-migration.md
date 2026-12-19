# 配置迁移与既有实例保护

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

把业务从一台已有轻量应用服务器换到另一台实例、另一套套餐或另一个地域，或在资源栈中更换 `DATASOURCE::SWAS::Instance` 的查询目标、调整刷新策略时，用本页区分哪些动作只是只读引用切换、哪些才是重建目标配置，并确定动源实例前必须完成的保护。单台查询的输入、返回字段与可用性核对见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)，批量圈定见[按条件批量查询已有实例](knowledge://clouds/aliyun/products/swas/batch-query-instances.md)。

## 只读引用切换不等于迁移

先分清诉求：源、目标两台实例都已存在且目标满足要求时，通常只需只读引用切换加下文的目标复核；目标实例或目标套餐、地域的配置尚不存在时，才走创建与数据搬迁路径。

按[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)，`DATASOURCE::SWAS::Instance` 只按必填 `InstanceId` 查询指定地域下一台实例的详细信息，输入只有 `InstanceId` 与 `RefreshOptions`（两者均允许更新，改动属于资源栈更新而非实例重建），返回套餐、镜像、磁盘、网络与到期等字段（如 `PlanId`、`ImageId`、`Disks`、`NetworkAttributes`、`ExpiredTime`）。据此区分三类动作：

- 换查询目标：改 `Properties.InstanceId` 绑定的实例 ID，只改变资源栈读到哪台实例的详情，不搬移数据、不改动源实例，也不把源实例纳入本栈的生命周期。查询成功只证明读到了详情。
- 栈更新时刷新：`RefreshOptions` 只控制资源栈更新时是否重新查询，不是迁移开关；任一取值都不会对实例执行变更，也不会把源配置复制到新实例，取值语义与刷新后的回读确认见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)。
- 重建目标配置：目标实例或目标套餐、地域的配置尚不存在时，须用创建类资源或控制台另行创建实例、另行搬迁数据、另行处置源实例下线。数据源不能替代创建资源；删除数据源资源或整个资源栈都不代表源实例已迁移或已释放。

因此把 `InstanceId` 指向新实例、或设 `RefreshOptions: Always`，都不能当作“源实例已迁移/已纳管”的依据，也不能据此跳过目标地域复核与源实例备份。源实例仍按自身状态与到期时间存在，不再需要时先确认数据已备份或迁完，再按官方指引另行处置。`DATASOURCE::SWAS::Instances` 同理：改筛选条件或刷新只改变命中集合，不改动实例本身。

## 迁移方式怎么选

| 诉求 | 选择 | 依赖与边界 |
| --- | --- | --- |
| 同一台实例只要更高规格 | 套餐升配，不换实例、不改查询目标 | 仅支持升配且以套餐为单位，会重启；公网/私网 IP、系统、防火墙、快照、自定义镜像与到期时间不变，见[数据盘与套餐升配](knowledge://clouds/aliyun/products/swas/disk-and-upgrades.md) |
| 降配、单独调整 CPU/内存/带宽、多块数据盘或跨规格族 | 新建目标实例承载，或评估迁移到 ECS | SWAS 不支持这些调整，边界见[数据盘与套餐升配](knowledge://clouds/aliyun/products/swas/disk-and-upgrades.md) |
| 换到另一个地域 | 在目标地域复核套餐与镜像后新建目标实例，数据另行搬迁 | 套餐与镜像按地域独立提供；数据源没有地域输入，返回值 `RegionId` 仅标识实例所属地域，跨地域实例须分别在对应地域的栈中查询 |
| 把已配置环境复制到新实例 | 优先使用 SWAS 自定义镜像 | 数量与保留边界见[备份、快照与系统重置](knowledge://clouds/aliyun/products/swas/backup-and-reset.md)；在目标地域的可用性以 `ListImages` 查询结果为准，不据镜像 ID 推断跨地域复制能力，见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md) |
| 只是引用另一台已有实例，不搬数据 | 只读引用切换 | 下游读到的是目标实例自身的 IP、状态与到期时间，不是源实例的延续 |

## 迁移决策顺序

1. 复核目标地域套餐与镜像。先按目标地域的 [ListPlans](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listplans)、[ListImages](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listimages) 复核可用套餐与镜像，再确定目标 `PlanId`、`ImageId`；不照搬源地域的选择，也不把源实例查询返回的 `PlanId`、`ImageId` 直接当作目标地域可用值。目标实例已存在时，这一步落在目标实例自身返回的 `PlanId`、`ImageId`、`Disks` 上：在目标地域的栈中读取目标实例详情并对照业务需求，必要时再用上述接口核对该地域当前可选项；目标实例尚不存在时，才先选定套餐与镜像再创建。源端 `ResourceSpec`、`Disks`、`Image` 只作为容量与环境的对照基线，用来核对目标套餐是否覆盖现有数据量与负载；数据超过系统盘容量时先判断是数据盘需求还是升配需求。筛选与易错点见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
2. 动源实例前先备份。对源实例执行重置系统、更换镜像、回滚磁盘或释放前，先创建快照或自定义镜像并确认可用、确认恢复目标；快照不能下载或导出，重置或更换镜像后操作前创建的快照不能用于回滚，跨实例、跨地域的数据搬迁不能依赖快照导出。操作与保留边界见[备份、快照与系统重置](knowledge://clouds/aliyun/products/swas/backup-and-reset.md)、[管理快照](https://help.aliyun.com/zh/simple-application-server/user-guide/manage-snapshots)与[重置系统](https://help.aliyun.com/zh/simple-application-server/user-guide/reset-a-simple-application-server)。
3. 另行创建目标并搬迁数据。目标实例用创建类资源或控制台购买；复制已配置环境优先用 SWAS 自定义镜像，其在目标地域的可用性以 `ListImages` 查询结果为准；业务数据另行搬迁并验证完整。
4. 目标配置复核后再切流。用单实例数据源读取目标实例详情，先确认结果来自目标实例的最新查询：`RefreshOptions` 只控制栈更新时是否刷新，需要最新状态时显式设 `Always` 并触发栈更新，不要假定改绑查询目标本身已产生最新详情；再核对返回的 `InstanceId`、`RegionId` 确认读到的是目标地域的目标实例，再对照业务需求核对套餐、镜像、磁盘、网络与到期时间，并按可用性核对清单确认实例状态、业务状态、DDoS、禁用原因与到期各维度正常，再切换流量或下游引用，清单见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)。目标实例不继承源实例 IP；源、目标地址对照、受影响引用清单、切换与保留源实例的条件见[新建实例迁移的地址对照与切流](knowledge://clouds/aliyun/products/swas/migration-address-cutover.md)，网络前提见[防火墙与网络互通](knowledge://clouds/aliyun/products/swas/firewall-and-network.md)。
5. 源实例确认退役后再处置。目标承载业务、完成数据完整性与下游引用切换验证前，不重置、不释放源实例；源端 `ExpiredTime` 与 `ChargeType` 决定源实例还能保留多久，实例到期释放会清除其快照，迁移未完成或退役前先确认续费与备份留存。源、目标实例并存期间各自按套餐计费，确认退役后及时处置源实例，避免双份费用长期延续。释放是独立的生命周期操作，与资源栈中的查询无关。

## 栈侧改动的边界

- 切换查询目标只改 `Properties.InstanceId` 的引用来源，显式绑定调用方给出的实例 ID（`String`），并确认它承载的是栈部署地域内目标 SWAS 实例的 ID；不要把环境开关、交付标志等控制类参数绑到该属性，也不要误用批量数据源的 `InstanceIds` 输入。
- 调用方原有的参数声明与其余字段按原样保留：未被引用的参数仍可能由调用方传值，删除会破坏既有调用契约。
- 按环境决定是否查询时复用模板中已有的条件，并让数据源与引用它的输出、下游资源使用同一条件，避免引用被跳过的资源，写法见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)的“条件化查询”。
- 输出用 `Fn::GetAtt` 取该数据源支持的返回属性（如 `InstanceId`、`PublicIpAddress`）；只读查询与创建类资源支持的返回属性不同，属性名不能互换，也不把返回字段写进 `Properties` 输入。

## 易错边界

- 查询成功、更换查询目标或 `Always` 刷新都不代表源实例已迁移或已被资源栈纳管；据此跳过目标地域复核或源实例备份，会把数据置于无备份的高风险操作之下。
- 目标地域未复核就照搬源 `PlanId`、`ImageId`，可能创建失败或配出与预期不符的环境；套餐列表也不代表库存或创建可行性已检查。
- 数据源没有地域输入，查询地域即栈部署地域；跨地域迁移后要在目标地域的栈中查询目标实例，不能在原地域栈里读到它。
- 源实例返回的运行中状态不等于可服务，目标实例同样要按独立维度核对；只凭 `Status` 切流可能把业务切到被禁用、临近到期或被封禁的实例上。
- 快照随源实例到期释放而清除，且不能导出；把快照当唯一备份再释放源实例会丢失数据。

单台查询的完整属性、返回值与刷新语义见[DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)，批量筛选见[DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)。
