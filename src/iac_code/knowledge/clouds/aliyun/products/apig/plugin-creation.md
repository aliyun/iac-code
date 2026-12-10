# 在网关上创建插件

本专题面向 ROS 资源 `ALIYUN::APIG::Plugin`，说明插件创建前提、输入输出边界和未覆盖能力。返回[云原生API网关（APIG）](knowledge://clouds/aliyun/products/apig/apig.md)；字段完整性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-plugin)为准。

## 何时采用

需要在指定云原生API网关实例上启用某个插件能力，并且已取得插件类 ID 时，用本资源创建插件。插件提供的具体能力取决于所选插件类；当前资料未核实可用插件类清单，不在本页推断。

## 依赖与输入

- `GatewayId`（string，必填）：已有云原生API网关实例的 ID。
- `PluginClassId`（string，必填）：已存在插件类的 ID。
- 本资源不创建网关实例，也不创建或查询插件类；两者必须已存在并取得 ID。插件类自身的创建或查询 ROS 类型未在当前资料中核实，需要时查询官方 ROS 资源目录。
- 官方资源文档核实的输入仅以上两项。若任务还需要插件参数或插件与 API、路由的绑定关系，先查对应 ROS 资源类型和官方 schema，不要凭 APIG OpenAPI 参数推断本资源属性。

## 输出与易错边界

`Fn::GetAtt` 可取：`GatewayId`、`GatewayName`、`PluginClassId`、`PluginId`。

- `PluginId` 是创建出的插件 ID，常用于 `Outputs` 或后续绑定操作。
- `GatewayId`、`PluginClassId` 既是必填输入，也是合法输出。
- `GatewayName`、`PluginId` 仅是输出属性，写入 `Properties` 不合法。
- 插件绑定到 API、路由或生效范围不是本资源的已核实能力；相关资源未确认前，不要在本资源中拼造配置字段。

## 官方资料

- `ALIYUN::APIG::Plugin`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-plugin
- 产品概述：https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/what-is-cloud-native-api-gateway
