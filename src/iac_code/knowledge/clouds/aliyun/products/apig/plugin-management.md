# 定义插件类并创建插件

返回[云原生API网关（APIG）产品入口](knowledge://clouds/aliyun/products/apig/apig.md)。

## 先区分插件类与插件

`ALIYUN::APIG::PluginClass` 定义可复用的 Wasm 插件类，`ALIYUN::APIG::Plugin` 则根据已有插件类在指定网关下创建插件。已有插件类时无需重复创建 `PluginClass`；创建 `Plugin` 前必须能同时提供网关 ID 和插件类 ID。

插件类不接收 `Properties.GatewayId`，不要把它误写成网关下的插件实例。插件资源也不承担插件类的名称、版本、执行阶段或 Wasm 构件定义。[PluginClass 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-pluginclass)、[Plugin 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-plugin)

## 定义 Wasm 插件类

需要由当前栈声明新的插件类时，按以下三组准备信息；当前官方资源表将这些 `Properties` 字段均列为必填：

- 身份与版本：`PluginClassName`、`Description`、`Version`、`VersionDescription`。
- 执行方式：`ExecuteStage`、`ExecutePriority`，分别决定执行阶段和优先级。
- Wasm 构件：`WasmUrl`、`WasmLanguage`。

`Alias` 和 `SupportedMinGatewayVersion` 可选；需要限定兼容网关时，后者用于声明最低网关版本。`ExecuteStage`、`WasmLanguage` 的当前完整取值及构件要求见[PluginClass 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-pluginclass)或目标 schema，不从字段名或局部示例推断。

**标识边界：**官方 `Fn::GetAtt` 输出清单未公布 `PluginClassId`。因此不能假定可对 `PluginClass` 读取该属性，也不能据此推定 `Ref` 的返回值就是插件所需 ID。复用已有插件类时，由调用方提供 `PluginClassId`；要求同栈创建插件类与插件时，先确认当前官方是否提供受支持的 ID 获取方式，不编写未经验证的直接引用链。

## 在网关中创建插件

`ALIYUN::APIG::Plugin` 的 `Properties.GatewayId`、`Properties.PluginClassId` 均为必填 string，官方资源表将二者标为不支持更新；变更关联对象前，应按[Plugin 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-plugin)核对实际变更行为。

- 复用已有网关和插件类时，可分别通过 String 参数提供两个 ID。
- 同栈创建网关时，可通过网关资源的 `GatewayId` 输出建立这一部分依赖；插件类 ID 仍受上述输出边界约束。
- 创建后可读取 `PluginId`；官方输出还包括 `GatewayId`、`GatewayName`、`PluginClassId`。其中 `PluginId`、`GatewayName` 不应写入 `Properties`，而 `GatewayId`、`PluginClassId` 既是必填输入也在输出清单中。
- 若按官方 Plugin 示例为网关 ID 参数设置 `AssociationProperty`，已核实的取值为 `ALIYUN::APIG::Gateway::GatewayId`；不要据此拼造其他参数的元数据，通用写法见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

插件创建完成不代表路由、API 或后端服务已自动配置，相关对象需按各自资源定义另行编排。
