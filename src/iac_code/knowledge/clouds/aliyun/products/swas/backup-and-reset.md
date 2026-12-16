# 备份、快照与系统重置

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

重置系统前、清理或释放实例前，或为重要数据建立备份策略时使用本页。执行回滚、重置或更换镜像前，先确认数据恢复目标与备份是否可用。备份是配置迁移中动源实例的前置条件，迁移决策顺序见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/swas/config-migration.md)。

## 快照与回滚边界

- 创建快照不收费；单台实例最多可创建 3 个快照，同一账号快照数量上限为已创建实例数量的 3 倍且最多不超过 15 个。
- 服务器到期释放时，对应快照会被清除；依赖快照保留数据时，先确认实例到期与续费状态。
- 不支持下载或导出已创建的快照；需要离线留存或迁移到其他产品的数据，应另行备份，不能依赖快照导出。长期或异地保留需求先核对当前限制。
- 回滚磁盘是不可逆操作，从快照创建时间到回滚时间之间的数据会丢失；回滚时运行中的实例会自动停止。
- 重置系统或更换镜像前创建的快照会保留，但重置或更换镜像后无法用于回滚；如需恢复数据，应在重置前完成备份或迁移。

## 系统重置

- 重置系统会清除系统盘数据，操作前根据需要做好数据备份；数据盘数据不会因重置丢失。
- 实例状态需为运行中或已停机才能重置；重置后监控可能失效，可手动安装云监控插件。

## 自定义镜像

- 创建自定义镜像不收费，数量上限与快照一致：已创建实例数量的 3 倍，最多 15 个。
- 复制已配置环境优先使用 SWAS 自定义镜像；镜像查询与筛选见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。

快照操作见[管理快照](https://help.aliyun.com/zh/simple-application-server/user-guide/manage-snapshots)，重置操作见[重置系统](https://help.aliyun.com/zh/simple-application-server/user-guide/reset-a-simple-application-server)，数量与保留限制见[使用限制](https://help.aliyun.com/zh/simple-application-server/product-overview/limits)，费用口径见[计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)。
