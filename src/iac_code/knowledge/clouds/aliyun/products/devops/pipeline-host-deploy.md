# 流水线创建与主机部署编排

返回产品入口：[云效 DevOps（DEVOPS）](knowledge://clouds/aliyun/products/devops/devops.md)。

## 何时采用

- 需要用 ROS 创建云效流水线：声明 `ALIYUN::DEVOPS::Pipeline`，阶段编排以 YAML 文本交给 `Content`。
- 需要“构建后部署到主机”：再准备主机组（`ALIYUN::DEVOPS::HostGroup`），可同栈创建，也可复用已有主机组、由调用方提供其 ID，只在流水线 YAML 中引用其标识。
- 只创建流水线、不涉及主机部署时，不需要主机组与服务连接。
- 已有流水线只需挂接变量组时，不要重建 `Pipeline`，改用 `ALIYUN::DEVOPS::PipelineRelations`，见[变量组管理与流水线关联](knowledge://clouds/aliyun/products/devops/variable-group-relations.md)。

## Pipeline：配置判断

- 必填 `Content`、`Name`、`OrganizationId`，均位于 `Properties` 下，无嵌套配置对象。`Content` 是 string 属性，承载整段流水线 YAML：可写 YAML 字符串字面量，或经 `Ref` 引用 String 参数；不要拆成 map/list 结构，也不得据 YAML 内部结构推断 ROS 层级。
- `Content` 内部的阶段/任务语法属云效流水线 YAML（由 sources、stages、jobs、steps 等节点组成），本页不提供固定 YAML 结构，也不得在 YAML 中臆造 ROS 引用；写入前按官方文档核对：[流水线 YAML 入门与语法细则](https://help.aliyun.com/zh/yunxiao/user-guide/yaml-preliminary-experience/)、[步骤 steps 清单](https://help.aliyun.com/zh/yunxiao/user-guide/step-steps-list)。
- 官方文档未列出其他可选属性，`Ref` 返回值语义未核实；其他部署模式的条件必选项以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline)为准，不得臆造。

最短局部片段（示意 `Content` 经参数传入；占位符须替换为用户指定名称，不得原样交付）：

```json
"Properties": {
  "Content": {"Ref": "<流水线YAML参数>"},
  "Name": {"Ref": "<流水线名称参数>"},
  "OrganizationId": {"Ref": "<企业ID参数>"}
}
```

## HostGroup：配置判断

- 必填 `Name`、`OrganizationId`、`ServiceConnectionId`。`ServiceConnectionId` 的 schema 类型是 integer：经 `Number` 参数传值时最终必须解析为整数，不能因参数类型是 Number 就传入小数，也不要写成字符串。服务连接须已存在、由调用方提供；本次离线资料未收录创建服务连接的 ROS 资源类型，如需创建先查官方 ROS 资源目录（入口见产品入口页），不臆造资源类型。
- 纳管主机的两种方式：按 ECS 标签筛选（`EcsLabelKey` 与 `EcsLabelValue` 配合使用，适合主机已统一打标的场景），或显式机器清单 `MachineInfos`（list，位于 `Properties` 下）。官方文档给出的 `MachineInfos` 列表项字段：`MachineSn`（String，必填，主机实例 ID）、`InstanceName`、`Ip`、`AliyunRegionId`（String，可选）；完整定义以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup)为准，不得凭 ECS API/SDK 参数推断额外字段。两种方式如何组合、是否互斥，离线材料未核实，按官方 schema 确认后再写。
- 可选属性只在用户要求或条件需要时写入，不主动补默认值：
  - `Type`：主机组类型，当前仅支持 `ECS`；`EcsType`：ECS 类型，当前文档记载仅支持 `ECS_ALIYUN`。两者为当前文档记载，版本敏感，以官方 schema 为准。
  - `AliyunRegion`：阿里云地域；`EnvId`：环境绑定。
  - `TagIds`（list）：标签 ID 列表，长度约束 Min 0 / Max 10。
- `Ref` 返回值语义未核实，需要时先查官方 schema。

## 同栈编排：流水线引用主机组

1. 两资源共用同一企业 ID（含义与获取方式见产品入口）。
2. 构建及构建后的主机部署阶段写在 `Content` 的 YAML 中。需要把主机组标识注入 `Content` 时，用 `{"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}` 取值，再配合 `Fn::Sub`/`Fn::Join` 拼接进 YAML 文本，形成隐式创建依赖；注入位置与部署步骤键名属云效流水线 YAML 语法，按上文官方 YAML 语法与步骤清单核对后写入，不得臆造。
3. `Content` 完全由外部参数提供、未引用主机组，而编排要求主机组先就绪时，在资源条目上用 `DependsOn` 显式声明顺序；`DependsOn` 只声明创建顺序，不会自动填充 ID。
4. 需要导出时分别输出 `PipelineId` 与 `HostGroupId`。按条件选择性创建是 ROS 通用能力，不是云效产品限制：资源条目挂 `Condition` 时，引用其属性的输出挂同一条件，避免条件不成立时输出指向不存在的资源；通用写法见 [ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 把 `Content` 当 ROS 嵌套对象拆分，或凭 YAML 结构推断 ROS 层级；离线校验只能保证 ROS 结构正确，不能验证 YAML 语义。
- `ServiceConnectionId` 传字符串或小数。
- 主机组与流水线的企业 ID 不一致时部署目标不可用；模板内共用同一企业 ID 参数最稳妥。
- 在 `Pipeline` 上臆造指向主机组的属性；把“构建后主机部署”这一场景选择推广为产品全局限制。
- 凭 ECS API/SDK 参数推断 `MachineInfos` 字段，或把未核实的 YAML 部署键名写成确定事实。
- 离线校验只覆盖模板结构，不证明企业 ID、服务连接有效性、权限、库存或云端部署结果。
