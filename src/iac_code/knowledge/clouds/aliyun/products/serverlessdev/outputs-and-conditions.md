# 输出项目信息与按条件创建

[返回 Serverless 开发平台入口](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)。需要输出写法细节、按条件创建或多环境条件时读本页；只建项目、输出不带条件的最小模板按[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)单页定稿即可。

修复草稿或核对条件化输出时，按 ①资源与输出使用同一条件名 → ②`Fn::GetAtt` 的目标是同模板已声明的该项目逻辑 ID、属性名取官方已列出的 `Name` → ③输出挂该资源的同一 `Condition` 的顺序核对下方两节，本页一次读完即可。业务属性与参数的绑定规则见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)的「最小声明与参数绑定」，本页不重复。

## 可用的输出写法

- 官方返回值仅列出 `Fn::GetAtt` 的 `Name`（项目名称），写法：`{"Fn::GetAtt": ["<项目资源逻辑ID>", "Name"]}`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)）。第一个元素必须是同一模板 `Resources` 中已声明的该资源逻辑 ID（与资源键逐字一致），不能指向参数或伪参数；其他 GetAtt 属性名未经官方列出，需要时先查 ROS `GetResourceType`，不要臆造。
- `Ref` 对该资源的返回值未在官方页说明；需要 `Ref` 语义时经 ROS `GetResourceType`（`ResourceType=ALIYUN::ServerlessDev::Project`）或官方页核对后再使用，不要假定它返回项目名。

## 按条件创建项目

是否启用条件创建由业务需要决定，不是该资源的必填约束。同一模板在多个环境复用、需要按参数取值决定是否创建项目时，用 `Conditions` 配合 `Fn::Equals`；条件可挂到 `Resources` 与 `Outputs`，见官方[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)与 [Fn::Equals](https://help.aliyun.com/zh/ros/user-guide/function-equals)。

常见示例（局部片段；`Environment`、`CreateProject` 与取值 `production` 均为示例占位，不是完整枚举；`<项目资源逻辑ID>` 是资源键占位符，按实际声明替换；操作数顺序仅示意常见写法，官方示例也有值在前、`Ref` 在后的写法）：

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
  "Value": {"Fn::GetAtt": ["<项目资源逻辑ID>", "Name"]}
}
```

- 需要区分多个环境时，为每个环境值分别定义条件项，再按设计挂到对应资源与输出。多个声明想共用同一 `Name` 时，先按下文「同名多声明的取舍」核对条件是否可能同时成立。

资源条件只决定项目是否创建，不是自动部署开关：条件成立且非空 `Spec.TemplateConfig` 存在时，仍会创建默认环境并自动部署。混合两种模式的拆分方法与意外部署排查见[按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)，部署配置本身见[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)。

## 同名多声明的取舍

同一模板按环境声明多个 `ALIYUN::ServerlessDev::Project` 时，「条件不同」不等于「可以共用同一名称」。取舍只依据两条已核实事实：

1. `Name` 需唯一且创建后不可变更（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)标注「允许更新：否」），冲突在创建时由服务端校验暴露；命名格式与改名代价见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)「命名约束」「复用已有项目还是同栈新建」。
2. 资源级 `Condition` 只决定该声明是否创建（官方[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)），不豁免名称唯一性，也不会把多个声明合并成同一个项目。

按以下顺序判断，命中即停：

1. **列出全部项目声明及其条件。** 未挂 `Condition` 的声明始终参与创建，与任何条件声明都可能同时创建。
2. **核对条件能否同时成立。** 按参数的全部可能取值求值（有 `AllowedValues` 按其全集，没有则按任意合法输入），不要只代入本次栈的输入。同一参数的多个 `Fn::Equals` 比较不同常量时互斥；条件来自不同参数或经复合逻辑组合时，不能凭直觉假定互斥，须按官方 Conditions 文档对所有可达输入组合逐一核对。
3. **可能同时创建 → 不得共用同一 `Name`。** 同名声明同时创建会因唯一性冲突而创建失败，不能都建成。按业务意图二选一：确实需要多个项目（如按环境各建一个）→ 各取满足命名正则的不同名称；本就只想要一个项目 → 收紧条件使每次至多一个声明成立，或合并为单个声明。收紧条件是业务取舍，不是对名称约束的豁免。
4. **名称输入按声明拆开。** 多个声明引用同一个名称参数（形如 `"Name": {"Ref": "<名称参数>"}`）等于把同一取值喂给每个会创建的声明，只有可证明互斥时才成立；可能同时创建时，为每个声明绑定各自的名称参数或不同字面量，不要只改条件却留下共享的名称输入。
5. **仅当能证明至多一个生效 → 才可复用同名。** 例如互斥条件覆盖全部可达组合、其余声明恒不成立；证明不了就按第 3 步处理，不要赌条件恰好不重叠。
6. **改完按全部可达输入复核。** 收紧条件可能让某些环境一个项目都不创建：确认每个目标环境仍恰好命中一个声明、非目标环境全部不命中；名称或声明数量变化后，输出与下游引用随之调整（对照写法见[按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)「部分环境只建项目时怎么选」）。新增环境取值、放宽 `AllowedValues`、改用其他参数或复合条件后，原有互斥证明即失效，须重跑本顺序。

名称创建后不可改，同名冲突无法靠栈更新改名修复，取舍必须在创建前定稿；冲突已发生时的去留与迁移评估见[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)「复用已有项目还是同栈新建」。唯一性由服务端在创建时校验，作用范围现有资料未给出，离线只能核对格式与条件逻辑，不能证明名称可用；条件重叠时具体哪个声明失败、栈如何回滚，官方摘录未说明，以实际资源事件为准。

该判据与部署开关无关：无论声明是否带 `Spec.TemplateConfig` 都适用。按环境混合「只建项目 / 创建即部署」的互斥拆分与输出对照片段，见[按条件创建时的自动部署排查](knowledge://clouds/aliyun/products/serverlessdev/conditional-create-auto-deploy.md)「部分环境只建项目时怎么选」。

## 易错边界

- 输出引用了带条件的项目资源，却没有挂同一条件。
- 使用未经核实的 GetAtt 属性名，或假定 `Ref` 返回项目名。
- 把参数当作 `Fn::GetAtt` 的目标，或引用未在同一模板声明的资源。
- 以为挂了不同 `Condition` 就能让多个声明共用同一 `Name`：条件可能同时成立时仍违反唯一性，见「同名多声明的取舍」。
- 多个声明共用同一个名称参数，却只代入本次栈的输入判断条件，或收紧条件后未复核目标环境是否仍有声明命中。
