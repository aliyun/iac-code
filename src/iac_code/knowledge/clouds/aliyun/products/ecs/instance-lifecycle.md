# ECS 重启与状态排查

仅运行中（`Running`）的 ECS 可重启。在 `Stopping` 或 `Starting` 时不能用 `RebootInstance` 再次重启。`ForceStop=true` 只改变关机方式，有数据丢失风险。核实状态和授权后优先正常重启。

[接口说明](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-rebootinstance)

重启是异步操作。实例处于停止中或启动中时，先核实原操作。重启已受理就用 `DescribeInstanceStatus` 间隔查询，不要建议或发起第二次重启。恢复 `Running` 后核验服务。长时间无进展时查看实例事件和关机进度，必要时联系支持。

[停止中排查](https://help.aliyun.com/zh/ecs/support/troubleshooting-and-resolution-to-instance-issues-in-the-stopping-state)

遇到 `403 IncorrectInstanceStatus`，先复查实例状态和接口前提，不能仅凭 HTTP 403 判定缺少权限。
