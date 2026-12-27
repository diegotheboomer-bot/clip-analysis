import SwiftUI

/// The top of a page: title and round buttons on one line, the page scrolls away softly under it.
struct Page<T: View, C: View>: View {
    let title: String
    var teams = false
    @ViewBuilder let side: T
    @ViewBuilder let content: C
    var body: some View {
        ScrollView { VStack(alignment: .leading, spacing: 0) { content }.frame(maxWidth: .infinity, alignment: .leading).padding(.horizontal, Brand.side).padding(.top, 6).padding(.bottom, 24) }
            .defaultScrollAnchor(UserDefaults.standard.bool(forKey: "low") ? .bottom : nil)      // the build takes a picture of the lower half too
            .scrollIndicators(.hidden).scrollDismissesKeyboard(.interactively)
            .safeAreaBar(edge: .top) {
                VStack(spacing: 2) {
                    HStack(spacing: 10) { Text(title).font(.largeTitle.bold()).lineLimit(1).minimumScaleFactor(0.7).accessibilityAddTraits(.isHeader); Spacer(); side }.frame(height: 48).padding(.horizontal, Brand.side)
                    if teams { TeamChips() }
                }.padding(.bottom, 8)
                .background { VStack(spacing: 0) { Brand.back; LinearGradient(colors: [Brand.back, Brand.back.opacity(0)], startPoint: .top, endPoint: .bottom).frame(height: 14) }.padding(.bottom, -14).ignoresSafeArea().allowsHitTesting(false) }      // nothing shows through behind the title
            }
            .background(Brand.back.ignoresSafeArea())
    }
}

/// One tap from team to team; the choice counts for every page.
struct TeamChips: View {
    @Environment(Store.self) private var store
    var body: some View {
        ScrollView(.horizontal) {
            HStack(spacing: 24) {
                ForEach(store.c.teams) { t in
                    let on = store.team.id == t.id
                    Button { withAnimation(.snappy) { store.c.cur = t.id } } label: { Text(t.name).font(.headline).foregroundStyle(on ? .white : Brand.mute).frame(height: 44).overlay(alignment: .bottom) { if on { Capsule().fill(.white).frame(height: 3).padding(.bottom, 4) } } }
                        .buttonStyle(Whole()).accessibilityAddTraits(on ? .isSelected : [])
                }
            }.padding(.horizontal, Brand.side)
        }.scrollIndicators(.hidden).sensoryFeedback(.selection, trigger: store.c.cur)
    }
}

struct RoundButton: View {
    let icon: String, name: String, act: () -> Void
    var body: some View { Button(action: act) { Image(systemName: icon).font(.body.weight(.semibold)).frame(width: 44, height: 44) }.buttonStyle(Whole()).glassEffect(.regular.interactive(), in: .circle).accessibilityLabel(name) }
}

/// The heading of a block, with one thing to do or to know on the same line.
struct Title: View {
    let text: String
    var more = ""
    var note = ""
    var act: () -> Void = {}
    init(_ t: String, more: String = "", note: String = "", act: @escaping () -> Void = {}) { text = t; self.more = more; self.note = note; self.act = act }
    var body: some View {
        HStack { Text(text).font(.title3.bold()); Spacer(); if !note.isEmpty { Text(note).small() }; if !more.isEmpty { Button(more, action: act).font(.body.weight(.semibold)).foregroundStyle(Brand.mute).buttonStyle(Whole()) } }.lineLimit(1).padding(.top, 34).padding(.bottom, 12)
    }
}

extension View {
    /// What belongs together lies on one ground. One per group, never one inside another.
    func group() -> some View { padding(.horizontal, 16).card() }
}

struct Face: View {
    let name: String
    var body: some View { Text(name.split(separator: " ").prefix(2).compactMap(\.first).map(String.init).joined()).font(.subheadline.bold()).frame(width: 40, height: 40).background(Brand.card2, in: .circle).accessibilityHidden(true) }
}

/// Lines under each other, all with the same columns: a picture of 40, then the text. No box around them.
struct Rows<D: Identifiable, V: View>: View {
    let list: [D]
    @ViewBuilder let row: (D) -> V
    var body: some View {
        VStack(spacing: 0) { ForEach(Array(list.enumerated()), id: \.element.id) { i, x in if i > 0 { Thin() }; row(x) } }.group()
    }
}
struct Thin: View { var body: some View { Divider().padding(.leading, 52) } }
struct Row: View {
    var icon = ""
    var face = ""
    let title: String
    var note = ""
    var value = ""
    var arrow = true
    var body: some View {
        HStack(spacing: 12) {
            if !face.isEmpty { Face(name: face) } else if !icon.isEmpty { Image(systemName: icon).font(.body.weight(.semibold)).frame(width: 40, alignment: .leading).accessibilityHidden(true) }
            VStack(alignment: .leading, spacing: 1) { Text(title).fontWeight(.semibold); if !note.isEmpty { Text(note).small() } }.lineLimit(1)
            Spacer(minLength: 8)
            if !value.isEmpty { Text(value).foregroundStyle(Brand.mute).lineLimit(1) }
            if arrow { Image(systemName: "chevron.right").font(.footnote.weight(.semibold)).foregroundStyle(Brand.mute).accessibilityHidden(true) }
        }.frame(height: 62).contentShape(.rect)
    }
}

/// People who opened the invite and wait for a yes.
struct Waiting: View {
    @Environment(Store.self) private var store
    let list: [(team: Team, person: Person)], showTeam: Bool
    var body: some View {
        VStack(spacing: 0) {
            ForEach(Array(list.enumerated()), id: \.element.person.id) { i, x in
                if i > 0 { Thin() }
                HStack(spacing: 12) {
                    Face(name: x.person.name)
                    VStack(alignment: .leading, spacing: 1) { Text(x.person.name).fontWeight(.semibold); Text(showTeam ? "\(x.person.role.rawValue), \(x.team.name)" : x.person.detail).small() }.lineLimit(1).minimumScaleFactor(0.85)
                    Spacer(minLength: 4)
                    Button { withAnimation { store.answer(x.person, in: x.team.id, false) } } label: { Image(systemName: "xmark").font(.body.weight(.semibold)).foregroundStyle(Brand.mute).frame(width: 44, height: 44) }.buttonStyle(Whole()).accessibilityLabel("Decline \(x.person.name)")
                    Button { withAnimation { store.answer(x.person, in: x.team.id, true) } } label: { Text("Let in").font(.subheadline.weight(.bold)).foregroundStyle(.black).padding(.horizontal, 14).frame(height: 40).background(.white, in: .rect(cornerRadius: Brand.r2)) }.buttonStyle(Press()).accessibilityLabel("Let in \(x.person.name)")
                }.frame(height: 66)
            }
        }.group()
    }
}

/// A sheet to change something: always Cancel left, Save right.
struct Edit<C: View>: View {
    @Environment(\.dismiss) private var dismiss
    let title: String
    var ok = true
    let save: () -> Void
    @ViewBuilder let content: C
    var body: some View {
        NavigationStack {
            Form { content }.navigationTitle(title).navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                    ToolbarItem(placement: .confirmationAction) { Button("Save") { save(); dismiss() }.disabled(!ok) }
                }
        }.presentationDragIndicator(.visible)
    }
}
