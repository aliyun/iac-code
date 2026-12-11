# 启用或停用跟踪日志记录

## 能力与边界

`ALIYUN::ACTIONTRAIL::TrailLogging` 对已存在的跟踪开启或停止日志记录（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging#concept-266645)）。两个属性均直接位于 `Properties` 下：

- `Enable`（boolean，必填）：`true` 启用记录、`false` 停止记录，是布尔值不是字符串；启用与停用都要显式写值，不能省略或依赖缺省。
- `Name`（string，必填）：目标跟踪名称，6–36 字符，可含小写字母、数字、短划线（`-`）、下划线（`_`），取值须与已有跟踪完全一致；跟踪命名须以小写字母开头等完整规则见[创建跟踪并选择投递目标](knowledge://clouds/aliyun/products/actiontrail/trail-delivery.md)。

本资源不创建跟踪，也不能修改投递目标；新建跟踪与投递配置见投递专题。停用仅停止事件记录，不删除跟踪本身或投递目标。

## 决策：复用已有跟踪还是同栈创建

- 复用已有跟踪：模板只声明 `TrailLogging`，跟踪名称经已声明参数传入（`Ref`），此用法不要求同模板声明 `Trail`。跟踪存在性无法离线校验，应向调用方确认名称与就绪状态，不臆造跟踪已存在的结论。
- 同栈创建并启用：`Name` 用 `Fn::GetAtt` 取 `Trail` 资源的输出属性 `Name`，引用本身已建立隐式依赖（跟踪先于日志开关创建），无需额外 `DependsOn`。
- 两个资源共享同一个名称参数（各自 `Ref`）时不存在隐式依赖，须用资源级 `DependsOn` 指向跟踪，保证其先就绪。
- `Fn::GetAtt` 只能取已声明资源的合法输出属性；参数与伪参数只能作为 `Ref` 的目标，两类目标集合不可混用。

最小局部片段（同栈引用，逻辑 ID 与参数名以任务指定为准，不得用示例名替代）：

```json
"Properties": {
  "Name": {"Fn::GetAtt": ["AuditTrail", "Name"]},
  "Enable": true
}
```

## 状态确认与投递排查

`Fn::GetAtt` 可用输出如下，精确类型与语义以[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging#concept-266645)为准：

- `IsLogging`：确认当前是否处于记录状态，不要以模板部署成功代替状态确认。
- `LatestDeliveryError`、`LatestDeliveryTime`：记录已开启但事件缺失时，先定位最近一次投递失败的原因与时间（常见为投递目标缺失或角色权限不足），再回查投递目标与角色权限（见[投递专题](knowledge://clouds/aliyun/products/actiontrail/trail-delivery.md)）。
- `StartLoggingTime`、`StopLoggingTime`：核对启停操作的实际生效时间。

这些是运行时结果，可写入 Outputs 供调用方确认，离线结构校验不能替代。

## 易错边界

- `Name` 与实际跟踪名称不一致，或跟踪尚未创建、未就绪，启用失败。
- 共享名称参数却缺 `DependsOn`，启用先于跟踪创建执行。
- 把 `Enable` 写成字符串 `"true"`，或误以为本资源能创建跟踪、修改投递目标。
- 把 `IsLogging` 等输出当作离线可校验的值，或把创建成功等同于投递正常；云端跟踪是否存在、权限是否满足属运行时前提，离线核对不宣称已验证。
