# FC3 函数并发额度

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。`ALIYUN::FC3::ConcurrencyConfig` 用于为单个函数预留账号并发额度，避免这部分额度被其他函数使用。

## 何时采用，依赖什么

资源通过 `FunctionName` 附着到已有或同栈函数，与 `ALIYUN::FC3::Function` 生命周期独立。复用已有函数时直接传函数名，同栈函数可引用其 `FunctionName` 输出；只有需要保障该函数的并发份额时才声明本配置。

`FunctionName` 与 Integer 类型的 `ReservedConcurrency` 均必填。预留并发包含该函数预留实例和按量实例的总并发，账号实际可用配额须在目标账号核实。[ConcurrencyConfig Schema 与官方示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-concurrencyconfig)

不要把三种配置混用：

- `ReservedConcurrency` 是函数预留的账号并发额度。
- Function 的 `InstanceConcurrency` 是单实例同时处理的请求数，见[函数规格](knowledge://clouds/aliyun/products/fc3/fc3-function.md)。
- 预留实例数量由 `ALIYUN::FC3::ProvisionConfig` 管理，见[预留实例配置](knowledge://clouds/aliyun/products/fc3/provisionconfig.md)。

## 数值、更新与输出边界

中文资源 Schema 未给 `ReservedConcurrency` 数值范围。官方示例参数元数据中的 `MaxValue: 300` 只是示例输入约束，不是产品全局上限；应根据业务并发与账号配额确定取值，不照抄示例。

官方属性表将 `FunctionName` 和 `ReservedConcurrency` 标为不可更新，不能假设调额必定原地生效，变更前需预览 ROS 行为。本资源没有 `Fn::GetAtt` 输出；需要函数标识时读取输入或 Function 的输出，不要对 ConcurrencyConfig 取 `FunctionName`。

Schema 未展开的配额与运行行为应查官方产品资料并在目标账号验证。模板合法不代表额度充足或函数已经达到预期并发。
