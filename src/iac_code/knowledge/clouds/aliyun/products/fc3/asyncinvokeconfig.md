# FC3 异步调用与事件去向

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。本页适用于 `ALIYUN::FC3::AsyncInvokeConfig`，说明异步任务、事件保留、重试和结果目标的选择。

## 何时单独声明异步配置

该资源为单个函数设置异步调用行为，通过 `FunctionName` 附着到已有或同栈函数，与 `ALIYUN::FC3::Function` 生命周期独立。复用已有函数时直接传函数名，不为配置异步行为重复创建 Function；同栈函数可引用其 `FunctionName` 输出建立依赖。

Boolean 类型的 `AsyncTask` 控制异步任务模式，不要写成 `StatefulInvocation`。所有 ROS 属性位于 `Properties` 顶层，没有 `AsyncConfig` 包装对象，不能按 FC API 请求体另加一层。官方 ROS 属性表未列版本或别名的 `Qualifier` 字段；确有按版本配置的需求时，先核对当前 Schema，不从 `PutAsyncInvokeConfig` API 参数推断。

## 重试、存活和结果目标怎样选

- `MaxAsyncEventAgeInSeconds` 限制事件最大存活时间，官方 Schema 给出 1~604800 秒；ROS CDK 参考列默认 86400。它决定过期事件还能保留多久，不是函数执行超时。
- `MaxAsyncRetryAttempts` 控制异步失败后的最大重试次数。ROS CDK 参考列 0~8、未配置时默认 3，中文 Schema 属性表未列该范围；需要精确边界时同时核对目标 Schema 与账号侧行为，不把重试次数当作无限兜底。
- `DestinationConfig.OnSuccess` 与 `DestinationConfig.OnFailure` 分别配置成功、失败目标；一旦声明其中一个对象，其 `Destination` 必填。目标描述符格式和可用目标服务以 FC 官方定义为准，不能凭服务名称猜测拼接。
- `FunctionName` 必填，其余能力按业务需要选择。成功/失败目标自身的存在、权限与可达性不由本资源保证。

完整嵌套结构和可运行片段见[AsyncInvokeConfig Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-asyncinvokeconfig)，默认值补充见[ROS CDK AsyncInvokeConfigProps](https://cdk.alibabacloud.com/java/ROS-CDK-fc3/Structs/AsyncInvokeConfigProps/)。

## 变更与引用边界

官方属性表将本资源属性标为不可更新，不能假设改重试、存活或目标配置只是无中断的原地修改；应先预览 ROS 变更行为，再安排变更。

本资源没有 `Fn::GetAtt` 输出。需要函数标识时，复用输入参数，或对已声明的 `ALIYUN::FC3::Function` 读取 `FunctionName`、`FunctionId`、`ARN`，不要对 AsyncInvokeConfig 取这些属性。函数配置与执行角色见[FC3 函数配置](knowledge://clouds/aliyun/products/fc3/fc3-function.md)。
