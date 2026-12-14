# 创建即部署与部署角色选择

[返回 Serverless 开发平台入口](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)。仅创建项目、不做自动部署的基础配置见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)。

## 何时采用

决定项目创建后是否立即自动部署、是否使用自定义部署角色，或排查「为什么创建项目就触发了部署」时阅读本页。适用于 `ALIYUN::ServerlessDev::Project` 的 `Spec`（map，可选）配置。只建项目、不涉及模板配置与部署角色时不必读本页，直接用[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)。

## 只建项目还是创建即部署

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)的 Spec 与 TemplateConfig 属性定义：

- 希望项目创建后立即拥有默认环境并完成一次部署：提供非空 `Spec.TemplateConfig`。官方定义明确：非空时会自动创建默认环境，并完成自动部署。把它当作会触发实际部署动作的配置，而不是静态描述；不希望在创建阶段发生部署时不要写入该字段。
- 仅创建项目、部署另行安排：省略 `TemplateConfig`（连同不需要的 `Spec`），不会触发自动部署，项目本体不含环境。
- 资源 `Condition` 不能替代上述部署配置判断。同一模板按环境复用、需要混合只建项目与创建即部署时，见[按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)。

## TemplateConfig 的条件必填与依赖

- `TemplateName`（string）：`TemplateConfig` 内必填。提供了 `TemplateConfig` 却漏写 `TemplateName` 是典型错误；只创建项目时不存在这一要求。
- `Parameters`（map，可选）：项目模板的参数，键、类型与取值由选定的项目模板定义，填写前先核对该模板的参数定义，不要猜测参数名或补默认值；它与 ROS 模板顶层 `Parameters` 是两回事。
- 可用的项目模板名称及其参数定义不在本资源 schema 内，需在 Serverless 开发平台侧或官方文档确认，不要臆造模板名。

局部片段（占位符仅示意结构）：

```json
"Spec": {
  "TemplateConfig": {
    "TemplateName": "<项目模板名称>",
    "Parameters": {"<模板参数键>": "<取值>"}
  }
}
```

## 部署角色：默认还是自定义

- 省略 `Spec.RoleArn`（string，可选）时，平台扮演主账号下的默认角色，官方给出的默认值为 `acs:ram::${your_main_account_ID}:role/aliyundevsdefaultrole`；默认角色权限满足需要时可不填。
- 需要按最小权限收敛部署权限或按环境隔离授权时，显式指定专用 RAM 角色，仅授予模板部署所需权限。
- 复用已有角色与同栈创建：复用已有角色时直接在 `RoleArn` 填入其 ARN；同栈创建时先在模板中声明 RAM 角色资源，再把该角色的 ARN 输出引用到 `RoleArn`。本资源不创建 RAM 角色，自定义角色须真实存在并可被开发平台扮演；授权与信任策略细节现有证据未覆盖，使用前查 RAM 与开发平台官方文档确认。
- 角色权限是否充分无法靠离线模板校验发现，部署阶段才会暴露；事前在 RAM 侧确认授权。
- 自动部署产生的环境与资源由平台管理，现有证据未覆盖其细节；排查部署结果时以开发平台控制台与官方文档为准，不要在 ROS 模板里虚构对应资源。

## 更新存量项目：先核对官方更新标记

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)属性表的「允许更新」列存在不一致：`Spec` 顶层标注「否」，而其子属性 `RoleArn`、`TemplateConfig`、`TemplateName`、`Parameters` 标注「是」。能否通过栈更新调整部署配置、更新是否触发重新部署，现有资料未说明；变更存量项目前经官方资源定义或 ROS `GetResourceType` 核对实际行为，不要据此推断可更新性或部署行为。`Name`、`Description`、`Labels` 均标注不允许更新，见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)。

## 易错边界

- 以为省略 `TemplateConfig` 也会自动部署，或提供了 `TemplateConfig` 却缺 `TemplateName`。
- 把项目模板参数写进 ROS 顶层 `Parameters`，而不是 `TemplateConfig.Parameters`；或填写未经核对的参数键。
- 把 `Spec`、`TemplateConfig`、`Parameters` 写成列表：它们都是 map 配置对象。
- 自定义角色权限不足：部署阶段才会暴露。
- 假定 `Spec` 配置可随意栈更新：官方更新标记不一致，先核对再变更。
