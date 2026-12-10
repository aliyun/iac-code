# 创建真实用户监控（RUM）应用

返回 [ARMS 产品入口](knowledge://clouds/aliyun/products/arms/arms.md)。本页对应 `ALIYUN::ARMS::Rum`，字段完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590)。

## 何时采用

- 需要通过 ROS 新建 RUM（真实用户监控）应用并由栈管理其生命周期时采用，监控终端用户的真实访问体验（页面性能、请求、异常）。它是独立创建型资源，无需为创建它额外声明其他 ARMS 资源。
- 只是读取已有 XTrace 应用的信息时，不要为查询而创建新应用，改用[查询已有链路追踪（XTrace）应用](knowledge://clouds/aliyun/products/arms/arms-query-xtrace-app.md)。
- 按被监控端类型选择 `SiteType`，官方枚举（小写）：`web`、`miniapp`、`ios`、`android`。

## 必填与条件必填

- 必填：`AppName`（应用名称，最长 64 字符）、`SiteType`。
- `PackageName`（Android 应用包名）仅在 `SiteType` 为 `android` 时必填，其他端类型不主动填写。
- 可写属性均直接位于 `Properties` 下，除 `Tags` 为列表外均为字符串，无嵌套配置对象。

最小局部片段（Android 场景，占位符按用户指定命名替换，不是默认命名）：

```json
"Properties": {
  "AppName": "<app-name>",
  "SiteType": "android",
  "PackageName": "<android-package>"
}
```

## 配置判断

- 通过参数传入 `AppName` 时，参数级长度约束（如 `MaxLength`）应与 64 字符上限对齐，避免通过参数校验却超出产品限制的输入；参数约束是模板输入约束，不改变产品字段限制。
- `Tags` 用于绑定标签，为键值对列表，最多 20 项（schema 标注 `Length.Max = 20`）；列表项子字段名未在离线摘要中给出，生成前经 ROS `GetResourceType` 或官方文档确认，不得凭 API/SDK 参数名推断嵌套字段。
- `RealRegionId` 可留空，或设置为华东 2 金融云（China East 2 Finance）；摘要未给出具体取值字符串，使用前经官方 schema 确认，不得推断其他取值。
- `Source` 为保留参数，不主动填写。`AppGroup`、`Description`、`Language`、`NickName`、`ResourceGroupId` 为可选字符串，仅在用户要求或场景需要时填写。

## 返回值与易错边界

- `Fn::GetAtt` 合法目标：`CdnDomain`、`Endpoint`、`Pid`，各字段详细语义以官方文档为准。
- 勿为非 `android` 端类型补填 `PackageName`；勿把 `Tags` 当作字符串写入，或未确认子字段名就自拟嵌套结构。
- `Tags`、`ResourceGroupId` 在本资源中是可写输入，与 XTraceApp 数据源中的只读输出方向相反，易错对比见[查询已有链路追踪（XTrace）应用](knowledge://clouds/aliyun/products/arms/arms-query-xtrace-app.md)。
- `Pid` 等输出与其他资源的互通限制见产品入口，不得默认连接。
