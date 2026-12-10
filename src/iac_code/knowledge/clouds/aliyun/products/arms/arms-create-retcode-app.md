# 创建浏览器监控（Retcode）应用

返回 [ARMS 产品入口](knowledge://clouds/aliyun/products/arms/arms.md)。本页对应 `ALIYUN::ARMS::RetcodeApp`，字段完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-retcodeapp#concept-2478123)。

## 何时采用

- 需要通过 ROS 新建浏览器监控（Retcode）前端应用并由栈管理时采用。它是独立创建型资源，与 Rum、XTraceApp 无必然依赖；输出互通限制见产品入口。
- 官方资料未给出它与 RUM 的产品级互通或迁移关系，两者按用户指定的监控形态选择，不得推断可互相替代。
- 选型前先确认目标地域在 `RegionId` 允许值内；不在时先经官方 schema 确认支持情况，不得推断枚举外地域可用。

## 必填输入与取值判断

三个必填属性均为字符串、直接位于 `Properties` 下，由调用方显式提供（字面值或 `Ref` 已声明参数）：

- `RegionId`：允许值 `cn-hangzhou`、`ap-southeast-1`；官方文档标注默认 `cn-hangzhou`，但该属性必填，模板中不代填默认值。
- `RetcodeAppName`：应用名称。官方资料未给出长度或字符约束，需要施加参数级长度约束时先查官方 schema，不得自拟上限，也不得沿用 Rum 的 64 字符上限推断。
- `RetcodeAppType`：应用类型。官方文档示例中的常见取值：`web`、`weex`、`mini_dd`、`mini_alipay`、`mini_wx`、`mini_common`。这是示例取值，不是完整校验白名单；按端类型选型前以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-retcodeapp#concept-2478123)与 ROS `GetResourceType` 为准。

最小局部片段（占位符按用户指定命名替换）：

```json
"Properties": {
  "RegionId": "cn-hangzhou",
  "RetcodeAppName": "<app-name>",
  "RetcodeAppType": "web"
}
```

## 配置判断

- `RegionId`、`RetcodeAppType` 的允许值是本资源的字段级约束，不是 ARMS 的全局地域或应用类型限制；不得因栈部署在其他地域而改写该列表。
- 用户未限定模板范围时，可在参数级用 `AllowedValues` 与官方允许值对齐，避免通过参数校验却不被资源接受的输入；参数约束不改变产品字段约束。用户限定仅使用指定资源、属性和输出时，按其约束交付，不额外添加元数据。
- 其他部署模式的条件必选项或版本差异，使用前经 ROS `GetResourceType` 核对官方 schema，无法确认时明确说明。

## 返回值与易错边界

- `Fn::GetAtt` 合法目标：`AppId`、`Pid`，只读，不能写入 `Properties`；详细语义以官方文档为准。
- `Pid` 在本资源中只是返回属性，不得默认用作其他资源的输入（互通限制见产品入口）。
- 常见错误：把 `RegionId` 允许值当成 ARMS 全局地域支持列表；给 `RetcodeAppName` 套用其他资源的长度上限；把只读的 `AppId`、`Pid` 写进 `Properties`。
- 目标地域的 ARMS 服务可用性、账号开通与权限属于部署前提，离线结构与引用校验不覆盖，不得据此宣称已可部署。
