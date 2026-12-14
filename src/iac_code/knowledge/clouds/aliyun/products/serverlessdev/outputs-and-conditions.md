# 输出项目信息与按条件创建

[返回 Serverless 开发平台入口](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)。需要输出写法细节、按条件创建或多环境条件时读本页；只建项目、输出不带条件的最小模板按[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)单页定稿即可。

修复草稿或核对条件化输出时，按 ①资源与输出使用同一条件名 → ②`Fn::GetAtt` 的目标是同模板已声明的该项目逻辑 ID、属性名取官方已列出的 `Name` → ③输出挂该资源的同一 `Condition` 的顺序核对下方两节，本页一次读完即可。业务属性与调用方参数的绑定规则见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)的「最小声明与参数绑定」，本页不重复。

## 可用的输出写法

- 官方返回值仅列出 `Fn::GetAtt` 的 `Name`（项目名称），写法：`{"Fn::GetAtt": ["<项目资源逻辑ID>", "Name"]}`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)）。第一个元素必须是同一模板 `Resources` 中已声明的该资源逻辑 ID（与参数命名所依据的逻辑 ID 保持一致），不能指向参数或伪参数；其他 GetAtt 属性名未经官方列出，需要时先查 ROS `GetResourceType`，不要臆造。
- `Ref` 对该资源的返回值未在官方页说明；需要 `Ref` 语义时经 ROS `GetResourceType`（`ResourceType=ALIYUN::ServerlessDev::Project`）或官方页核对后再使用，不要假定它返回项目名。

## 按条件创建项目

是否启用条件创建由业务需要决定，不是该资源的必填约束。同一模板在多个环境复用、需要按参数取值决定是否创建项目时，用 `Conditions` 配合 `Fn::Equals`；条件可挂到 `Resources` 与 `Outputs`，见官方[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)与 [Fn::Equals](https://help.aliyun.com/zh/ros/user-guide/function-equals)。

常见示例（局部片段；`Environment`、`CreateProject`、`Project` 与取值 `production` 均为示例占位，不是完整枚举；操作数顺序仅示意常见写法，官方示例也有值在前、`Ref` 在后的写法）：

```json
"Conditions": {
  "CreateProject": {"Fn::Equals": [{"Ref": "Environment"}, "production"]}
}
```

- 资源侧写 `"Condition": "CreateProject"`；条件不成立时资源不创建。
- 任何取该资源属性的输出必须挂同一 `Condition`，否则条件不成立时输出会引用不存在的资源：

```json
"ProjectNameOutput": {
  "Condition": "CreateProject",
  "Value": {"Fn::GetAtt": ["Project", "Name"]}
}
```

- 需要区分多个环境时，为每个环境值分别定义条件项，再按设计挂到对应资源与输出。

资源条件只决定项目是否创建，不是自动部署开关：条件成立且非空 `Spec.TemplateConfig` 存在时，仍会创建默认环境并自动部署。混合两种模式的拆分方法与意外部署排查见[按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)，部署配置本身见[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)。

## 易错边界

- 输出引用了带条件的项目资源，却没有挂同一条件。
- 使用未经核实的 GetAtt 属性名，或假定 `Ref` 返回项目名。
- 把参数当作 `Fn::GetAtt` 的目标，或引用未在同一模板声明的资源。
