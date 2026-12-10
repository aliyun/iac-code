# 按条件创建 IMM 项目并引用输出

返回主入口：[智能媒体管理（IMM）](knowledge://clouds/aliyun/products/imm/imm.md)。

本专题说明 IMM 项目按 ROS 条件创建时，资源、输出与引用如何配合，避免条件不成立时输出引用未创建的资源。类型选型、配额与依赖见[创建 IMM 项目：类型选型、依赖与复用决策](knowledge://clouds/aliyun/products/imm/project-creation.md)。

## 引用目标与条件配合

- `Ref` 用于引用模板中已声明的参数或资源；完整合法目标集合以官方 ROS 文档为准，不与 `Fn::GetAtt` 的资源输出目标混同。
- `Fn::GetAtt` 只能获取 `Resources` 中已声明资源的合法输出属性：`ALIYUN::IMM::Project` 用 `Project`，`ALIYUN::IMM::Project2` 用 `ProjectName`。不能把参数作为被取属性的资源，也不能获取官方输出属性列表之外的属性。
- `Outputs` 中引用的资源必须已在模板 `Resources` 中声明；输出值可用 `Ref` 或 `Fn::GetAtt` 表达，`Ref` 的返回值含义以官方资源文档为准。
- 资源按条件创建时，引用该资源的输出应使用同一个 `Condition`；条件不成立时资源不创建，输出也不应指向不存在的资源。
- `Condition` 位于资源定义或输出定义的顶层，与 `Type`、`Properties`、`Value` 同级；它不是 IMM 产品属性，不要写进 `Properties`。
- 条件只控制是否创建与是否求值，不改变属性的必填性：条件成立时创建的资源仍必须提供该类型的必填属性（`ALIYUN::IMM::Project` 为 `Project`，`ALIYUN::IMM::Project2` 为 `ProjectName`）。

以下为最短局部片段，仅示意结构；占位符必须替换为用户实际指定的名称，不能照抄：

```json
"Resources": {
  "<资源逻辑ID>": {
    "Type": "ALIYUN::IMM::Project2",
    "Condition": "<条件名>",
    "Properties": {
      "ProjectName": { "Ref": "<项目名参数>" }
    }
  }
},
"Outputs": {
  "<输出名>": {
    "Condition": "<条件名>",
    "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "ProjectName"] }
  }
}
```

## 容易踩的坑

- 只替换 `Type` 不同步改属性与输出：改用 `ALIYUN::IMM::Project` 时，`ProjectName` 改为 `Project`，`Fn::GetAtt` 的输出属性同步改为 `Project`。
- 条件资源与非条件输出组合：输出引用按条件创建的资源却未挂同一条件，条件不成立时输出会指向未创建的资源。
- 把 `Condition` 写进 `Properties`：条件属于 ROS 顶层字段，写错层级不会变成产品配置。
- 用参数作为 `Fn::GetAtt` 的目标，或混用两类资源的输出属性名。

## 边界

本页说明 ROS 条件结构与 IMM 输出属性的配合，不固化任何具体逻辑 ID、参数名或条件名。`Fn::GetAtt` 的可用输出属性以两个官方资源 schema 为准。

## 官方来源

- `ALIYUN::IMM::Project` 资源 schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8>
- `ALIYUN::IMM::Project2` 资源 schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2>
