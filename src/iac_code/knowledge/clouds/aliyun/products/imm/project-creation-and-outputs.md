# 创建项目并导出项目标识

两种类型的选型、必填属性与命名约束见[选择项目资源类型](knowledge://clouds/aliyun/products/imm/project-type-selection.md)，本页覆盖创建、引用与输出的写法。

## 何时采用：同栈创建还是复用已有

- **同栈创建**：项目应随本业务栈一起创建、更新与销毁时，在 `Resources` 中声明 `ALIYUN::IMM::Project` 或 `ALIYUN::IMM::Project2`，通过 `Outputs` 导出项目名，供后续媒体处理流程或其他栈引用。
- **复用已有项目**：项目已由其他栈或手工管理时，用 `String` 参数传入项目名直接引用，不在本栈重复声明项目资源，避免归属冲突与误删共享项目；被引用的项目须已存在，删除本栈不影响它。

## 依赖什么

- 项目名：`ALIYUN::IMM::Project` 写 `Properties.Project`，`ALIYUN::IMM::Project2` 写 `Properties.ProjectName`，均为 string 必填；每个资源须显式声明 `Properties` 对象。
- 访问 OSS 等其他云资源：通过 `ServiceRole` 指定 RAM 角色并授予 IMM；角色存在性与授权状态需在 RAM 侧确认，见[配置项目容量配额与访问授权](knowledge://clouds/aliyun/products/imm/project-quota-and-access.md)。
- 只补充必填或明确要求的属性，不主动为可选属性补齐默认值；明确指定的取值即使等于服务默认值，也要显式写入对应属性。

## 引用与输出判断

`Ref` 与 `Fn::GetAtt` 的合法目标集合不同，须分别核对，不得合并：

- `Ref` 可引用模板中已声明的资源、已声明的参数以及 ROS 支持的伪参数（清单以官方 ROS 文档为准）。
- `Fn::GetAtt` 只能获取已声明资源在官方输出属性列表中的属性，两类资源的可用输出属性见[选择项目资源类型](knowledge://clouds/aliyun/products/imm/project-type-selection.md)；不能把参数或伪参数当作被取属性的资源，也不能获取输出列表之外的属性。
- `Outputs` 引用的资源必须已在 `Resources` 中声明，ROS 据此建立输出对资源的依赖；输出值可用 `Ref` 或 `Fn::GetAtt` 表达，`Ref` 的返回值含义以官方资源文档为准，导出项目名时优先使用已核实的 `Fn::GetAtt` 输出属性。
- 条件创建：仅在部分环境创建项目时，在 `Conditions` 中用 `Fn::Equals` 比较参数引用与目标值；资源挂 `Condition` 时，引用它的输出应使用同一 `Condition`，避免条件不成立时输出引用未创建的资源。

## 最短局部示例

以下为占位符局部片段（非完整模板），占位符须替换为实际指定的逻辑 ID 与参数名：

```json
{
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::IMM::Project2",
      "Properties": {
        "ProjectName": { "Ref": "<项目名参数>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "ProjectName"] }
    }
  }
}
```

改用 `ALIYUN::IMM::Project` 时，必填属性与输出属性换为 `Project`；`<项目名参数>` 须已在 `Parameters` 中声明且 `Type` 为 `String`。

## 容易踩的坑

- `Fn::GetAtt` 的属性名与资源类型不匹配（对应关系见选型专题），或把目标写成参数、伪参数。
- 条件资源的输出未挂同一 `Condition`，条件不成立时输出引用悬空。
- 输出引用了未在模板中声明的资源。

字段定义见官方资源文档：[ALIYUN::IMM::Project](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)、[ALIYUN::IMM::Project2](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)。
