# 数据盘与套餐升配

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

应用数据超过系统盘容量、需要购买或扩容数据盘，或评估套餐升配时使用本页。套餐已包含系统盘、公网带宽和流量能力，不要为同一能力重复配置 ECS 系统盘或 EIP；容量不足时先判断是数据盘需求还是系统盘需求。

## 数据盘购买、续费与扩容

- 单实例系统盘数量为 1 块；每台实例最多挂载 1 块单独计费的数据盘。
- 数据盘单独包年包月计费，与实例绑定，不能单独卸载；数据盘费用是否纳入总价见[套餐计费与选型比较](knowledge://clouds/aliyun/products/swas/billing-and-plan-selection.md)。
- 数据盘到期日与所挂载实例一致；实例和数据盘必须一起续费，不能单独为实例或数据盘续费。
- 创建实例时已同时购买数据盘的，后续只能扩容这块数据盘，不能再新增第二块。
- 数据盘与系统盘物理隔离，不能将数据盘空间合并到系统分区，也不支持通过 LVM 扩容原系统分区；需要更大系统盘时升级套餐。

## 套餐升配

- 套餐仅支持升配，不支持降配；仅支持以套餐为单位升级，不支持单独升级 CPU、内存、系统盘或带宽，也不支持跨实例规格族或跨云盘类型升级。
- 升级会引起服务器重启，请在业务低峰期执行；升级后公网/私网 IP、操作系统、防火墙、快照、自定义镜像和服务器到期时间保持不变。
- 持续监控资源使用情况，容量不足时考虑升级套餐；需要多块数据盘、单独调整规格或更复杂资源配置时，评估迁移到 ECS。

数据盘操作见[挂载数据盘](https://help.aliyun.com/zh/simple-application-server/user-guide/attach-a-data-disk)，升配限制见[升级套餐配置](https://help.aliyun.com/zh/simple-application-server/user-guide/upgrade-a-simple-application-server)，配额类限制见[使用限制](https://help.aliyun.com/zh/simple-application-server/product-overview/limits)。
