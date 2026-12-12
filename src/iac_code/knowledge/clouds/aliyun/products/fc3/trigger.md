# 配置事件触发器

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

为函数声明定时、HTTP、OSS 等事件入口时用 `ALIYUN::FC3::Trigger`，与函数生命周期独立，按 `FunctionName` 附着到同栈新建或已有函数。本页仅覆盖 FC3；旧版 FC 2.0 用 `ALIYUN::FC::Trigger`，见[旧版事件触发器](knowledge://clouds/aliyun/products/fc3/legacy-fc-trigger.md)。必填 `FunctionName`、`TriggerType`、`TriggerName`、`TriggerConfig`（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)）。部署期只执行一次的初始化动作用 `ALIYUN::FC3::FunctionInvoker`，不要用触发器替代，见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)。

## 依赖与写法

- 易错点：触发器类型属性名是 `TriggerType`，不是 `Type`。`TriggerName` 只能含字母、数字、下划线、短划线，不能以数字或短划线开头，长度 1~128。
- `FunctionName`：同栈函数用 `Fn::GetAtt` 取其 `FunctionName`；来自参数或字面量时须确保目标函数已存在。
- `TriggerConfig`（Map）与 `TriggerType` 配套，内部字段用 FC API 小驼峰（不是 ROS 大驼峰），不得凭字段名推断层级：
  - 定时（`timer`）：`cronExpression`（如 `@every 4m` 或 CRON `0 0 4 * * *`）、`enable`（Boolean，写布尔字面量，不要带引号）、可附加 `payload`（String，事件内容）。字段定义见 [TimerTriggerConfig](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-timertriggerconfig)。
  - HTTP（`http`）：常用 `authType`、`methods`；`disableURLInternet: true` 时访问默认公网 URL 返回 403。见 [HTTPTriggerConfig](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-httptriggerconfig)与[HTTP 触发器概述](https://help.aliyun.com/zh/functioncompute/http-triggers-overview)。
- `InvocationRole`（可选）：事件源（如 OSS）调用函数的角色，与函数执行角色 `Function.Role` 用途不同；是否必填取决于触发器类型与授权方式，定时触发器不需要。`SourceArn`（可选）：事件源 ARN，OSS、Tablestore 等触发器需要。`Qualifier`（可选）：绑定的函数版本或别名，默认 `LATEST`，版本发布见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)。完整字段见 [CreateTriggerInput](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-createtriggerinput)。

## 更新与输出

`FunctionName`、`TriggerType`、`TriggerName`、`SourceArn` 不允许更新，改动这些字段不能原地生效；`TriggerConfig`、`Description`、`InvocationRole`、`Qualifier` 允许更新。`Fn::GetAtt` 可取 `TriggerId`、`FunctionName`、`TriggerName`；HTTP 类还可取 `UrlInternet`（公网地址）、`UrlIntranet`（内网地址）。触发器只声明入口，实际调用权限与可达性由部署方验证。

最短局部片段（占位符）：

```json
{
  "Type": "ALIYUN::FC3::Trigger",
  "Properties": {
    "FunctionName": {"Ref": "<函数名参数>"},
    "TriggerName": "<触发器名>",
    "TriggerType": "timer",
    "TriggerConfig": {"cronExpression": "<周期表达式>", "enable": true}
  }
}
```
