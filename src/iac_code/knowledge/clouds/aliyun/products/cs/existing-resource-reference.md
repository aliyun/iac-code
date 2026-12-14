# 引用既有资源与参数选择器

返回主入口：[容器服务 Kubernetes 版（CS / ACK）](knowledge://clouds/aliyun/products/cs/cs.md)。

## 何时采用

- 复用既有 VPC、交换机、安全组、SSH 密钥对、镜像、SLS Project、集群 ID 等：声明 String 参数由调用方输入，用 `Ref` 按 ID/名称引用；不在模板中重新创建这些资源，也不硬编码 ID。无默认值要求时不设置 `Default`；调用方要求逐项外部输入时，声明为无默认值的必填参数，不用默认值替代输入。
- 同栈新建的资源：下游资源用 `Ref` 或 `Fn::GetAtt` 引用其输出（如节点池、数据源取集群的 `ClusterId`）。
- 只读查询既有集群信息用数据源：见[查询既有集群的节点池](knowledge://clouds/aliyun/products/cs/nodepool-query.md)。

## 参数名由调用方决定：显式绑定优先

- 资源属性名与参数名是两套名字：属性名在资源 `Properties` 下，参数名在 `Parameters` 下由调用方指定；不要把属性名直接当参数名 `Ref`。
- 调用方已显式命名的输入（如既有集群 ID 参数、控制部署的开关参数）按该名字声明参数，并显式 `Ref` 到对应位置：资源输入绑定对应属性，控制部署的开关参数只在条件表达式中被引用，不是资源属性；禁止再为同一用途生成一个默认命名的重复参数，否则调用方传入的参数被闲置，资源读到的是另一个空输入。调用方明确给出的资源逻辑 ID 与参数名是命名约束，必须原样使用，不得按默认规则改名或另造逻辑 ID；下游 `Ref`/`Fn::GetAtt` 引用一律指向该逻辑 ID。尤其不要用按资源类型名派生的名字替代调用方给定的逻辑 ID，也不要把该名字挪作输出名或跨栈导出名等其他用途，或据此添加调用方未要求的输出导出字段。
- 识别调用方给定的逻辑 ID：需求中「〈名称〉对应／为／使用某 ROS 资源类型（由栈创建或配置）」这类句子是资源声明，〈名称〉就是 `Resources` 下的资源逻辑 ID（资源 Name），必须原样声明。主语即使是普通英文词（含「导出／交付／部署」语义）也仍是逻辑 ID，不能降格为动作描述；句右「CS 产品的〈资源〉」可能只写类型简称（如 `ClusterAddons`），那是类型指代、只用于确定 `Type`，不是资源名或默认参数前缀。官方语法规定资源 Name 在模板内唯一，模板其他部分通过它引用资源（[ROS 资源（Resources）语法](https://help.aliyun.com/zh/ros/user-guide/resources)）。不要把这类名称误读成输出名或跨栈导出名，也不要因句中出现「导出／交付」字样而改用资源类型名派生的逻辑 ID；默认命名约定为「逻辑 ID 拼接属性原名」时，前缀同样取该调用方给定的逻辑 ID。
- 只有调用方未指定名称的其余输入，才按调用方模板规范新增默认命名参数，同一用途只生成一个参数。参数类型遵循资源定义：整型属性用 Number，对象与列表用 Json 参数整体承载并整体 `Ref`。
- 核对要点：每个必填属性都有绑定目标，每个声明的参数都在属性、条件或输出中被引用（只被条件引用也算已使用，不要据此删除或另建重复参数），没有同用途的重复参数，资源逻辑 ID 与调用方给定的一致，参数定义内没有多写调用方未要求的字段，输出引用的资源类型与属性匹配。组件安装场景的具体绑定见[为既有集群安装与更新组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。

## 参数定义只写被要求的字段

- 调用方限定「仅使用要求的字段」时，`Parameters` 下每个参数只保留被点名的字段（如 `Type`、`AllowedValues`、`NoEcho`）；`Description`、`Label`、`Required`、`AssociationProperty` 等描述或元数据字段未被要求就不写，避免引入调用方未声明的字段。
- 「必填、无默认值」用**不写 `Default`** 表达：未设默认值且创建资源栈时未提供参数值，ROS 会报错；`Required` 只影响控制台前端是否显示必填星号、不参与参数校验，且设了 `Default` 时仍会用默认值（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。不要以 `Required: true` 替代「无默认值」，调用方未要求时不添加该字段。
- `AllowedValues` 按调用方给定的顺序原样写入；`NoEcho` 只加在被点名的参数上（如承载敏感配置的 Json 参数）。
- 本节的字段最小化以调用方限定为前提；调用方未作最小化限定时，`Description` 等描述性字段按调用方模板规范使用，不是全局禁用描述字段。

## 条件表达式：按调用方指定原样写入

- 条件在 `Conditions` 中由 `Fn::And`、`Fn::Or`、`Fn::Not`、`Fn::Equals` 定义，`Fn::Equals` 比较两个值是否相等；资源与输出项通过 `Condition` 字段挂接条件（[ROS 条件（Conditions）语法](https://help.aliyun.com/zh/ros/user-guide/conditions)）。
- 调用方指定条件名、判断函数与操作数顺序（如要求参数 `Ref` 在前）时，按指定原样写入 `Conditions`；即使另一种操作数顺序语义等价，也不改写、不换函数、不改条件名。
- 只声明调用方要求的条件；不额外添加未被要求的条件、依赖、元数据或策略。资源与引用其输出的输出项挂同一条件的规则见[为既有集群安装与更新组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)与[查询既有集群的节点池](knowledge://clouds/aliyun/products/cs/nodepool-query.md)。

## 输出项字段与跨栈引用边界

- `Outputs` 下每个输出项由输出名称与 `Value`（必需）及可选的 `Description`、`Condition`、`Label` 组成（[ROS 输出（Outputs）语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。官方输出语法没有 `Export` 字段，不要在输出项里臆造导出块；此规则只约束输出项字段集合，不否定需求中的词作为资源逻辑 ID 或输出名。
- 跨资源栈获取其他栈的输出用 `Fn::GetStackOutput`，按目标资源栈（名称或 ID）与输出名称取值（[Fn::GetStackOutput](https://help.aliyun.com/zh/ros/user-guide/function-getstackoutput)），不靠输出项内的导出字段实现。需求文字里出现「导出／交付」不等于要求跨栈导出；只有调用方明确要求共享输出时才设计跨栈引用。

## 引用规则：Ref 与 Fn::GetAtt

两者合法目标不同，必须分别判断，不得合并为同一组合法目标：

- `Ref`：可引用本模板已声明的资源、已声明的参数或支持的 ROS 伪参数（如 `ALIYUN::Region`；伪参数清单以 ROS 官方文档为准）。引用参数取参数值；引用资源取其 ID 或指定返回值。
- `Fn::GetAtt`：只能获取本模板**已声明资源**的合法属性，写法为 `["资源逻辑 ID", "属性名"]`；参数与伪参数不能作为被取属性的目标。
- 最短局部片段（占位符，属性名以官方 schema 为准）：

```json
{"Ref": "<资源逻辑ID或参数名>"}
{"Fn::GetAtt": ["<集群资源逻辑ID>", "ClusterId"]}
{"Fn::GetAtt": ["<节点池资源逻辑ID>", "NodePoolId"]}
```

## 控制台参数选择器（AssociationProperty）

- `AssociationProperty` 是 `Parameters` 下对应参数定义内的参数级元数据（不是资源 `Properties`），用于控制台资源选择器，必须与参数用途一致，不得用相近名称替代。
- CS 场景引用既有资源的常用映射（常见示例，并非穷尽清单）：

| 参数用途 | AssociationProperty | 常用联动 Metadata |
| --- | --- | --- |
| 已有 VPC | `ALIYUN::ECS::VPC::VPCId` | `RegionId` |
| 已有交换机 | `ALIYUN::VPC::VSwitch::VSwitchId` | `RegionId`、`ZoneId`、`VpcId` |
| 已有 SSH 密钥对 | `ALIYUN::ECS::KeyPair::KeyPairName` | `RegionId` |
| ECS 实例规格 | `ALIYUN::ECS::Instance::InstanceType` | `RegionId`、`ZoneId`、`InstanceChargeType` |
| ECS 镜像 | `ALIYUN::ECS::Image::ImageId` | `RegionId`、`InstanceType` |
| 已有 ACK 集群 ID | `ALIYUN::CS::Cluster::ClusterId` | 联动以官方 ROS 文档为准 |

- 联动在 `AssociationPropertyMetadata` 中用 `${参数名}` 引用其他参数（如交换机参数的 `VpcId` 联动 `${<VPC参数名>}`）；`${ALIYUN::Region}` 引用栈所在地域。
- 未列出或无法确认的取值，查询 [ROS 官方文档](https://help.aliyun.com/zh/ros/developer-reference/)确认后再使用，不得臆造，也不得把某一场景的取值推广为产品全局默认。
- `String` 表示文本输入，不是资源选择器；取值被明确指定时按指定值设置，不以选择器替代。
