# 预留实例与并发配置选择

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。预留实例用于减少冷启动；它既不是函数单实例并发，也不是函数预留的账号并发额度。先区分资源体系，再选择对应 ProvisionConfig。

## FC3：按函数配置预留实例

`ALIYUN::FC3::ProvisionConfig` 为函数配置预留实例以及定时、指标追踪策略。`FunctionName`、`DefaultTarget` 必填，`Qualifier` 可选；`DefaultTarget` 是 Integer，官方摘要给出的范围为 0~299。目标函数须已存在或同栈先建；使用 `Qualifier` 时，其指向及可用性须按函数现状核实，账号可用配额也需另行确认。[FC3 ProvisionConfig Schema 与示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-provisionconfig)

选择时区分三个概念：

- `DefaultTarget` 管理预留实例目标数量，不等于并发请求总数。
- `ALIYUN::FC3::ConcurrencyConfig` 的 `ReservedConcurrency` 预留账号并发额度，详见[并发额度配置](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md)。
- `ALIYUN::FC3::Function` 的 `InstanceConcurrency` 是单实例同时处理的请求数，见[函数规格与并发](knowledge://clouds/aliyun/products/fc3/fc3-function.md)。

官方属性表将 FC3 ProvisionConfig 的属性标为不可更新，且未列 `Fn::GetAtt` 输出。不要假设修改 `DefaultTarget` 或策略只是一次原地更新，也不要为它编造输出；变更前预览 ROS 行为，实际实例就绪状态与冷启动效果需部署后验证。

## 旧版 FC：同时定位服务、函数与别名

`ALIYUN::FC::ProvisionConfig` 为旧版服务下指定函数别名配置固定预留实例。`ServiceName`、`FunctionName`、`Qualifier`、`Target` 全部必填，目标服务、函数和别名须先存在或建立明确的同栈依赖。`ServiceName` 长度 1~128，`Target` 为 Integer；已核对的官方摘要未给 `Target` 数值范围，不要从 FC3 的 `DefaultTarget` 范围倒推。[旧版 ProvisionConfig Schema 与示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-provisionconfig#concept-2487597)

旧版可输出 `FunctionName`、`Qualifier`、`Resource`、`ServiceName`、`Target`。这些输出不能套到 FC3 类型，FC3 的 `DefaultTarget` 也不能写成旧版的 `Target`。

该资源配置的是指定 `Qualifier` 的预留实例，不是 Alias 的主版本字段。执行[已有别名仅切换版本](knowledge://clouds/aliyun/products/fc3/alias-version-rollout.md)时，不应借机修改 ProvisionConfig；若还需调整 `Target` 或其定位属性，那属于另一项变更，必须纳入差异和变更集检查。预留配置是否存在不代表调用一定经过预期版本，实际路由仍需按别名与版本另行核实。
