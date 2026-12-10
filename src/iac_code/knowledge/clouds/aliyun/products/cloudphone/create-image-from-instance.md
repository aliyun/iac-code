# 从云手机实例创建自定义镜像

## 何时采用

需要把一台已有云手机实例的当前状态固化为新的自定义镜像、并把新镜像 ID 交给下游使用时，在 ROS 模板中声明 `ALIYUN::CloudPhone::Image`。它创建新镜像，不做查询；只需读取已有镜像信息时改用[查询已有云手机镜像](knowledge://clouds/aliyun/products/cloudphone/query-existing-image.md)。

## 前置依赖：来源实例怎么给

前置依赖是已存在的云手机实例：唯一必填属性是 `InstanceId`（string），填来源实例 ID。实例 ID 由参数传入还是同栈 `Ref`/`Fn::GetAtt`，按主入口“复用已有资源还是同栈创建”选择；实例自身的资源类型与字段不在本目录覆盖范围，按主入口的查证入口查官方 ROS 资源目录确认，不得臆造类型名。

## 命名与描述的配置判断

以下均为 `Properties` 顶层扁平字段，无嵌套配置对象或列表项；不要凭字段名或 API/SDK 参数推断额外 ROS 层级。

- `ImageName`（string）按官方摘要为可选：2~128 个字符；常见允许字符包括字母、数字、冒号(:)、下划线(_)、连字符(-)。官方摘录在此截断，完整字符集以[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudphone-image)为准，不要把上述常见示例当作完整枚举或校验白名单。任务明确要求命名时必须显式提供并满足约束。
- `Description`（string）可选：2~256 个字符，不能以 `http://` 或 `https://` 开头。
- 必填性以官方 ROS schema 为准：官方摘要标 `ImageName` 为可选；若目标环境 `GetResourceType` 返回不同必填性，以其为准；不得凭 `CreateImage` 等 API/SDK 参数或记忆推断 ROS 属性必填性。

## 输出与下游引用

可用输出属性（`Fn::GetAtt` 合法目标）：`CreateTime`、`Description`、`ImageCategory`、`ImageId`、`ImageName`、`IsSelfShared`、`OsName`、`OsNameEn`、`OsType`、`Platform`、`Progress`、`Usage`。

- 下游引用新镜像使用 `ImageId`；其余输出属性的语义与取值摘要未给出，以官方文档为准，不得臆造。
- 需要读取镜像状态（`Status`）时使用数据源的能力，见[查询已有云手机镜像](knowledge://clouds/aliyun/products/cloudphone/query-existing-image.md)；跨类型输出差异见主入口“关键约束与易错边界”。

最短局部片段（尖括号为占位符，非完整模板）：

```json
{
  "<镜像资源逻辑ID>": {
    "Type": "ALIYUN::CloudPhone::Image",
    "Properties": { "InstanceId": { "Ref": "<实例ID参数名>" } }
  }
}
```

输出新镜像标识：

```json
{ "Fn::GetAtt": ["<镜像资源逻辑ID>", "ImageId"] }
```

## 容易踩的坑

- 跨类型输入/输出混淆（`ImageId`、`Status`、`RefreshOptions` 的归属）集中在主入口“关键约束与易错边界”；本资源的 `Fn::GetAtt` 目标仅限上方输出列表。
- 来源实例是否处于可制作镜像的状态、账号是否有权限，无法离线确认；部署前按官方文档或 API 核实。

官方定义（属性、约束与输出的完整来源）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudphone-image
