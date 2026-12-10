# 配置审计日志

## 何时采用

审计日志基于日志服务 SLS，记录实例的写操作，不记录读操作，可用于安全审计、合规留痕、定位修改数据的用户和时间点，以及性能问题排查。来源：[审计日志](https://help.aliyun.com/zh/redis/user-guide/enable-the-new-audit-log-feature)。

## `ALIYUN::REDIS::AuditLogConfig`

该资源用于配置审计日志保留策略。完整定义见[AuditLogConfig 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-auditlogconfig)。

- `InstanceId` 必须指向已存在的实例 ID；官方文档建议可通过 `DescribeInstances` 查询实例 ID。
- `Retention` 是审计日志保留天数，取值为 1 到 365 的整数。
- 可用输出属性为 `InstanceId`，可用于回读该配置关联的实例，不输出保留天数。

## 操作决策

- **复用已有实例**：将实例 ID 作为外部输入，适合调整已有环境的留存策略；执行前先核对地域内其他实例的合规和成本要求。
- **同栈创建实例**：先创建实例并引用其实例 ID，适合新环境初始化审计策略；部署前统一地域保留要求。

## 影响面与成本

- 保留时长设置会应用至当前地域下所有已开通审计日志的实例，不是仅当前 `InstanceId` 指向的实例；修改前必须核对同地域其他实例的合规要求和费用。来源：[审计日志](https://help.aliyun.com/zh/redis/user-guide/enable-the-new-audit-log-feature)。
- 费用按审计日志存储空间和保存时长计算，地域之间收费标准可能不同；延长保留天数会直接增加存储成本。
- 写负载较高时，审计日志可能带来 5%–15% 的性能损失和一定延时抖动；应在安全审计、故障排查或合规需要时开启，并结合业务写负载评估。来源：[审计日志](https://help.aliyun.com/zh/redis/user-guide/enable-the-new-audit-log-feature)。
- 关闭审计日志后，已产生日志仍按原保留时长存储直至过期，期间可能继续产生费用。

## 易错边界

- 不要把审计日志当作读请求访问日志使用；官方明确不记录读操作。
- 命令参数过多、过长或总长度超限时，日志中的命令会截断显示；排查时不能默认命令文本完整。
- 修改 `Retention` 前先确认地域内所有已开通实例的保留要求，避免为满足单个实例而改变其他实例的合规或成本基线。
- `Retention` 不是字符串，也不是无上限字段；模板参数应具备可校验的数值范围。
