# 层版本与公共依赖复用

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。层用于复用公共依赖、自定义运行时或工具库，减少函数代码包中的重复内容。先确认使用旧版 `ALIYUN::FC::Layer` 还是 FC3 `ALIYUN::FC3::LayerVersion`，两者的代码字段和输出不能互抄。

## 旧版 Layer：准备代码与兼容运行时

`ALIYUN::FC::Layer` 独立创建旧版层，不要求随层创建 Service。`Code`、`CompatibleRuntime`、`LayerName` 必填，`Description` 可选。[Layer Schema 与官方示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-layer#concept-c972875)

会影响可用性的约束如下：

- `LayerName` 长度 1~64，并须匹配 `^[a-zA-Z][_a-zA-Z0-9-]+$`；长度与正则两个条件都要满足。
- `CompatibleRuntime` 是至少含一项的 List，即使只有一个运行时也不能写成字符串。文档中的运行时取值只是示例，目标函数是否兼容须结合当前官方定义核实。
- `Code` 至少提供 `ZipFile`，或成对提供 `OssBucketName` 与 `OssObjectName`。只写 OSS 名称的一半不构成有效来源；同时提供内联与 OSS 来源时 `ZipFile` 优先，不能把两种来源当作自动回退。
- 代码包须提前准备，OSS 对象存在、读取权限、ZIP 内容和运行时兼容性均属部署前或运行时检查目标，模板校验无法证明。

调用方需要把代码来源或运行时列表作为输入传入时，`Code` 与 `CompatibleRuntime` 可使用 Json 类型参数整体引用；参数类型不会放宽上述组合和列表约束。完整参数与资源写法直接采用[官方 Layer 示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-layer#concept-c972875)，不要把函数资源的其他 `Code` 子字段混入层。

## 发布后怎样引用

旧版 Layer 的 `Fn::GetAtt` 输出为 `Arn`、`LayerName`、`Version`。版本由发布结果产生，不应硬编码为固定值；函数需要层标识时使用 `Arn`，需要盘点名称或版本时再读取相应输出。

函数通过自身 `Layers` 属性引用层，而不是在层资源里反向列出函数。FC3 Function 的列表项格式见[Function Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)，函数侧写法与层发布字段是两套结构。旧版 Layer 与 FC3 Function 的跨版本兼容性未由现有资料确认，不得仅凭 ARN 可拼接就认定可用。

## FC3 LayerVersion：单独核对其契约

`ALIYUN::FC3::LayerVersion` 用于发布 FC3 层版本，供 FC3 函数复用依赖。已核对的官方摘要列 `LayerName` 必填，输出为 `LayerVersionArn`、`Version`、`LayerName`；其代码与兼容性配置应按该类型当前 Schema 逐项确认。[LayerVersion Schema 与官方示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-layerversion)

不要照搬旧版 Layer 的 `Code` 来源组合规则、`CompatibleRuntime` 单数属性名或 `Arn` 输出名。向 FC3 Function 的 `Layers` 传值时，应使用目标 LayerVersion 的实际合法输出，并核对函数运行时兼容性。若现有资料未确认某个必填组合或运行时枚举，应保留为待核实项，而不是从旧版类型推断。
