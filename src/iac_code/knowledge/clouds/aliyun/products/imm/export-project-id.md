# 导出项目标识与条件创建

返回产品主入口：[智能媒体管理（IMM）](knowledge://clouds/aliyun/products/imm/imm.md)。资源选型与属性约束见[创建与配置 IMM 项目](knowledge://clouds/aliyun/products/imm/create-project.md)。

## 何时采用

- 下游媒体处理流程或其他栈需要引用项目：在 `Outputs` 中导出项目标识。
- 多环境共用一份模板、由调用方参数决定是否创建项目：用 `Conditions` 控制资源创建，并让引用该资源的输出挂同一条件。仅需无条件创建时，直接声明资源与输出即可，不必引入条件。

## 引用与输出规则

`Ref` 与 `Fn::GetAtt` 的合法目标集合不同，须分别核对：

- `Ref` 可引用模板 `Resources` 中已声明的资源、`Parameters` 中已声明的参数，以及 ROS 支持的伪参数（清单以官方 ROS 文档为准）；对资源使用 `Ref` 时返回值的含义以该资源的官方文档为准。
- `Fn::GetAtt` 只能获取已声明资源的官方输出属性：`ALIYUN::IMM::Project` 用 `Project`，`ALIYUN::IMM::Project2` 用 `ProjectName`。不能把参数或伪参数作为被取属性的资源，也不能获取未在输出列表中的属性。
- `Outputs` 中引用的资源必须已在 `Resources` 中声明，ROS 据此建立输出对资源的依赖。

最短局部片段（非完整模板，占位符替换为实际标识）：

```json
{
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<项目资源逻辑ID>", "ProjectName"] }
    }
  }
}
```

资源为 `ALIYUN::IMM::Project` 时，输出属性改为 `"Project"`。

## 条件创建与条件化输出

- 环境参数与项目名参数须已在 `Parameters` 声明（`Type` 为 `String`）；参数由调用方提供，未要求默认值时不设 `Default`。
- 资源按条件创建时，引用它的输出应使用同一 `Condition`，避免条件不成立时输出引用未创建的资源。`Condition` 写在资源定义与输出定义的顶层（与 `Type` / `Properties` / `Value` 同级），不是 `Properties` 内的产品属性。
- 条件只控制是否创建与是否求值，不改变属性必填性：条件资源的 `Properties` 仍须显式声明并写全必填属性。
- 环境开关常用 `Fn::Equals` 比较参数引用与字符串字面值；需求方明确指定函数与操作数顺序时按其写法落实。限定环境参数取值时，`AllowedValues` 写在该参数定义内、与 `Type` 同级，取值与顺序按需求给定，条件比较的目标值取自该清单的字面值。

最短局部片段（非完整模板，并入完整模板时须补全 `ROSTemplateFormatVersion` 等顶层字段与 `Parameters` 声明；标识均为占位符）：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<环境参数>" }, "<目标值>"] }
  },
  "Resources": {
    "<项目资源逻辑ID>": {
      "Type": "ALIYUN::IMM::Project2",
      "Condition": "<条件名>",
      "Properties": { "ProjectName": { "Ref": "<项目名参数>" } }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<项目资源逻辑ID>", "ProjectName"] }
    }
  }
}
```

改用 `ALIYUN::IMM::Project` 时，必填属性与 `Fn::GetAtt` 输出属性均为 `Project`。

## 易错边界

- `Condition` 取值必须是 `Conditions` 中已声明的条件名，拼写与大小写逐字一致；引用未声明的条件或资源会校验失败。
- 项目名取值须满足对应类型的必填属性约束（见[创建与配置 IMM 项目](knowledge://clouds/aliyun/products/imm/create-project.md)与官方 schema：[ALIYUN::IMM::Project](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)、[ALIYUN::IMM::Project2](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)）。
