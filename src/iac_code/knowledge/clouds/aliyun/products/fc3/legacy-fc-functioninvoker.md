# 旧版部署期函数调用排查（FC 2.0）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

在旧版 FC 2.0 资源栈创建或更新时，需要主动执行一次已有函数（初始化数据、预热缓存、生成配置等）用 `ALIYUN::FC::FunctionInvoker`。它不是长期事件入口；持续事件入口用 `ALIYUN::FC::Trigger`。依赖 `ALIYUN::FC::Service` 与 `ALIYUN::FC::Function`，通过必填的 `ServiceName`+`FunctionName` 定位，可选 `Qualifier` 指定 `versionId` 或 `aliasName`。同栈创建时先声明 Service 与 Function，再用 `Fn::GetAtt` 取名称；复用已有对象时用参数 `Ref` 传入名称，不要虚构函数。FC3 场景改用 `ALIYUN::FC3::FunctionInvoker`，不声明 Service，字段不可互相套用（见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)与[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)）。不要把 `CheckAsyncInvocation` 与 FC3 的 `ALIYUN::FC3::AsyncInvokeConfig` 混淆，后者是函数级异步调用配置资源，见[异步调用配置](knowledge://clouds/aliyun/products/fc3/asyncinvokeconfig.md)。

## 常见故障与配置排查

按“条件 → 现象 → 处置”核对，判定与默认值来自 [ALIYUN::FC::FunctionInvoker 官方类型页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-functioninvoker)。

1. **入参不是 UTF-8 文本**
   - 条件：`Event` 在函数执行时按 UTF-8 字符串传递；二进制或其他编码先 Base64 编码再传入。
   - 现象：函数收到乱码、JSON/二进制解析失败，或载荷与发送侧不一致。
   - 处置：把二进制或其他编码载荷先转成 Base64 字符串再写入 `Event`，函数侧按 Base64 解码；不要直接写原始字节串，也不要假设 ROS 会自动转码。

2. **同步调用返回非 UTF-8**
   - 条件：同步调用（`Async` 未设或为 false）的 `Result` 必须是 UTF-8 编码字符串，否则 ROS 判定函数执行失败。
   - 现象：函数业务逻辑看似成功，但栈创建/更新报执行失败，或 `Outputs` 中的 `Result` 异常。
   - 处置：让函数返回 UTF-8 字符串；返回二进制时先 Base64 编码，接收方再解码。账号侧实际执行结果需部署方核实。

3. **异步调用未等待结果**
   - 条件：`Async` 默认 false；设为 true 表示异步调用。要等待并检查结果需显式设置 `CheckAsyncInvocation.Enabled: true`。`Enabled` 默认 false，`CheckInterval` 默认 10 秒，`CheckTimes` 默认 10 次；若声明该 Map，`Enabled`、`CheckInterval`、`CheckTimes` 均为必填，且 `CheckAsyncInvocation` 及其子属性均不允许更新。
   - 现象：栈显示创建成功但函数尚未完成或失败未被感知，形成“部署成功假象”；栈更新后想只改等待策略也会受阻。
   - 处置：需要阻塞等待时在创建时显式声明 `CheckAsyncInvocation`，按业务设置间隔与次数；后续变更不能依赖这些字段原地更新，需按官方更新/替换语义重新规划。该检查只作用于异步调用，不要当成同步调用的重试参数。

4. **是否真的触发调用**
   - 条件：创建时未指定 `ExecuteVersion` 不触发；更新时只有该值发生变化且变化后为整数才触发。
   - 现象：资源更新了但函数没有再次执行，或以为修改 `Event`、`Qualifier` 等也会触发。
   - 处置：需要再次调用时给 `ExecuteVersion` 一个新的整数值；不要靠改其他属性触发。若要让调用失败影响部署，再评估 `CheckError`（默认 false；true 且函数调用结果为失败时资源创建失败）。

## 结果读取

`Fn::GetAtt` 可取 `Result` 与 `ResultType`。`Async` 为 true 且 `ResultType` 为 NoResult 时表示没有调用结果，`Result` 为空；`Async` 为 false 时 `ResultType` 为 Success/Failure 分别表示执行成功/失败。先看 `ResultType` 再解释 `Result`，不要把异步空结果直接当成部署失败。

上述判断覆盖模板侧条件；实际函数是否执行成功、权限与网络是否满足，仍需部署方在目标账号核实。
